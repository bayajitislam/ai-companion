"""Centralized Recommendation Engine for Lashara Home Discovery.

Architecture:
  1. Candidate Generation — fetch a capped pool from the DB (never full table)
  2. Signal Queries — 2 bulk SQL queries, no N+1
  3. Weighted Scoring — deterministic formula, no random()
  4. Exploration Split — 80% personalized, 20% exploration (configurable)
  5. Recency Suppression — recently-shown characters are pushed to the bottom
  6. Cursor Pagination — excluded_ids list prevents duplicates across pages

Scoring weights (v1):

  PERSONALIZATION SIGNALS
  +40  user has favorited this character
  +30  user has an active conversation (updated within 14 days)
  +20  user has any historical conversation with this character
  +10  per user message sent (capped at +30 total)

  CATEGORY AFFINITY
  +15  character category == user's most-used category
  + 8  character category == user's second-most-used category

  GLOBAL POPULARITY (normalized 0–10)
  +10 * (char_conv_count / max_in_pool)

  FRESHNESS
  + 8  created within 30 days
  + 4  created within 90 days

  RECENCY SUPPRESSION
  -50  character in recently-shown window (cooldown not expired)
       → effectively sinks to bottom of personalized results

Cold-start (new user, no interactions):
  - All personalization signals = 0
  - Only popularity + freshness + diversity drive ranking
  - Result: feels quality-ranked, not random
"""
import uuid
from datetime import datetime, timedelta, timezone
from typing import Dict, List, Optional, Set, Tuple

from sqlalchemy import and_, func, or_, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.character import Character
from app.models.conversation import Conversation
from app.models.favorite import UserFavorite
from app.models.impression import UserCharacterImpression
from app.models.message import Message


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _ensure_utc(dt: Optional[datetime]) -> Optional[datetime]:
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt


# ---------------------------------------------------------------------------
# Scoring weights (centralized — never scattered across endpoints)
# ---------------------------------------------------------------------------
W_FAVORITE = 40
W_ACTIVE_CONVERSATION = 30       # conversation updated within 14 days
W_ANY_CONVERSATION = 20
W_MESSAGE_PER = 10               # per user message, capped at W_MSG_CAP
W_MSG_CAP = 30
W_FEATURED = 50                  # admin-curated/featured flag boost
W_CATEGORY_PRIMARY = 15
W_CATEGORY_SECONDARY = 8
W_POPULARITY_MAX = 10            # normalized 0–10
W_FRESH_30D = 8
W_FRESH_90D = 4
W_RECENCY_PENALTY = -50          # sink recently-shown characters

# Candidate pool cap — never load the full characters table into Python
CANDIDATE_POOL_SIZE = 500


class RecommendationService:
    """Stateless scoring engine — called once per page request."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def rank_candidates(
        self,
        user_id: Optional[uuid.UUID],
        excluded_ids: Set[uuid.UUID],
        category_filter: Optional[str],
        cooldown_hours: int,
        exploration_pct: int,
        page_size: int,
        seed: str,
    ) -> Tuple[List[Character], bool]:
        """Return up to page_size ranked characters with has_more flag.

        Parameters
        ----------
        user_id        : UUID of authenticated user (None = guest / cold-start)
        excluded_ids   : character IDs already shown in this session (no duplicates)
        category_filter: optional category name ('All' treated as None)
        cooldown_hours : recently-shown suppression window
        exploration_pct: 0–50, percentage of slots reserved for exploration
        page_size      : total slots to fill
        seed           : session seed for deterministic tiebreaking
        """
        # ------------------------------------------------------------------
        # Step 1: Candidate generation
        # ------------------------------------------------------------------
        candidates = await self._fetch_candidates(
            category_filter=category_filter,
            excluded_ids=excluded_ids,
        )

        if not candidates:
            return [], False

        # ------------------------------------------------------------------
        # Step 2: Bulk signal queries (no N+1)
        # ------------------------------------------------------------------
        signals = await self._fetch_signals(user_id=user_id, candidates=candidates)

        # ------------------------------------------------------------------
        # Step 3: Fetch recently-shown set
        # ------------------------------------------------------------------
        recently_shown_ids: Set[uuid.UUID] = set()
        if user_id:
            recently_shown_ids = await self._fetch_recently_shown(
                user_id=user_id, cooldown_hours=cooldown_hours
            )

        # ------------------------------------------------------------------
        # Step 4: Score all candidates
        # ------------------------------------------------------------------
        scored = self._score_candidates(
            candidates=candidates,
            signals=signals,
            recently_shown_ids=recently_shown_ids,
            seed=seed,
        )

        # ------------------------------------------------------------------
        # Step 5: Exploration split
        # ------------------------------------------------------------------
        ranked = self._apply_exploration_split(
            scored=scored,
            page_size=page_size,
            exploration_pct=exploration_pct,
        )

        has_more = len(scored) > page_size
        return ranked[:page_size], has_more

    # ------------------------------------------------------------------
    # Step 1: Candidate generation
    # ------------------------------------------------------------------
    async def _fetch_candidates(
        self,
        category_filter: Optional[str],
        excluded_ids: Set[uuid.UUID],
    ) -> List[Character]:
        """Fetch a bounded candidate pool. Never loads full table."""
        stmt = (
            select(Character)
            .where(
                Character.is_active == True,  # noqa: E712
                Character.is_public == True,  # noqa: E712
                Character.is_deleted == False,  # noqa: E712
                Character.approval_status == "approved",
            )
            .order_by(Character.created_at.desc())  # recent-first for candidate generation
            .limit(CANDIDATE_POOL_SIZE)
        )

        if category_filter and category_filter not in ("All", "all"):
            stmt = stmt.where(Character.category == category_filter)

        if excluded_ids:
            stmt = stmt.where(Character.id.not_in(list(excluded_ids)))

        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    # ------------------------------------------------------------------
    # Step 2: Bulk signal queries
    # ------------------------------------------------------------------
    async def _fetch_signals(
        self,
        user_id: Optional[uuid.UUID],
        candidates: List[Character],
    ) -> Dict:
        """
        Returns a dict of signal data for scoring.
        All signals fetched in at most 3 SQL queries, regardless of candidate count.
        """
        candidate_ids = [c.id for c in candidates]

        # Signal A: Global conversation counts (popularity)
        pop_stmt = (
            select(
                Conversation.character_id,
                func.count(Conversation.id).label("conv_count"),
            )
            .where(Conversation.character_id.in_(candidate_ids))
            .group_by(Conversation.character_id)
        )
        pop_result = await self.db.execute(pop_stmt)
        global_conv_counts: Dict[uuid.UUID, int] = {
            row.character_id: row.conv_count for row in pop_result
        }

        max_conv_count = max(global_conv_counts.values(), default=1) or 1

        # User signals (only if logged in)
        user_conv_data: Dict[uuid.UUID, Dict] = {}  # character_id -> {count, last_updated}
        user_fav_ids: Set[uuid.UUID] = set()
        user_categories: List[str] = []

        if user_id:
            # Signal B: User conversations with candidate characters + message counts
            fourteen_days_ago = _utc_now() - timedelta(days=14)
            user_conv_stmt = (
                select(
                    Conversation.character_id,
                    func.max(Conversation.updated_at).label("last_updated"),
                    func.count(
                        func.nullif(Message.sender == "user", False)
                    ).label("user_msg_count"),
                )
                .outerjoin(Message, Message.conversation_id == Conversation.id)
                .where(
                    Conversation.user_id == user_id,
                    Conversation.character_id.in_(candidate_ids),
                )
                .group_by(Conversation.character_id)
            )
            conv_result = await self.db.execute(user_conv_stmt)
            for row in conv_result:
                last_up = _ensure_utc(row.last_updated)
                user_conv_data[row.character_id] = {
                    "last_updated": last_up,
                    "user_msg_count": row.user_msg_count or 0,
                    "is_active": (
                        last_up is not None
                        and last_up > fourteen_days_ago
                    ),
                }

            # Signal C: User favorites
            fav_stmt = select(UserFavorite.character_id).where(
                UserFavorite.user_id == user_id,
                UserFavorite.character_id.in_(candidate_ids),
            )
            fav_result = await self.db.execute(fav_stmt)
            user_fav_ids = set(fav_result.scalars().all())

            # Signal D: User's category preferences (from ALL conversations, not just candidates)
            cat_stmt = (
                select(
                    Character.category,
                    func.count(Conversation.id).label("cat_count"),
                )
                .join(Conversation, Conversation.character_id == Character.id)
                .where(Conversation.user_id == user_id)
                .group_by(Character.category)
                .order_by(func.count(Conversation.id).desc())
                .limit(3)
            )
            cat_result = await self.db.execute(cat_stmt)
            user_categories = [row.category for row in cat_result if row.category]

        return {
            "global_conv_counts": global_conv_counts,
            "max_conv_count": max_conv_count,
            "user_conv_data": user_conv_data,
            "user_fav_ids": user_fav_ids,
            "user_categories": user_categories,
        }

    # ------------------------------------------------------------------
    # Step 3: Recently-shown set
    # ------------------------------------------------------------------
    async def _fetch_recently_shown(
        self,
        user_id: uuid.UUID,
        cooldown_hours: int,
    ) -> Set[uuid.UUID]:
        cutoff = _utc_now() - timedelta(hours=cooldown_hours)
        stmt = select(UserCharacterImpression.character_id).where(
            UserCharacterImpression.user_id == user_id,
            UserCharacterImpression.last_seen_at >= cutoff,
        )
        result = await self.db.execute(stmt)
        return set(result.scalars().all())

    # ------------------------------------------------------------------
    # Step 4: Score candidates
    # ------------------------------------------------------------------
    def _score_candidates(
        self,
        candidates: List[Character],
        signals: Dict,
        recently_shown_ids: Set[uuid.UUID],
        seed: str,
    ) -> List[Tuple[float, int, Character]]:
        """Returns list of (score, tiebreaker, character) sorted descending by score."""
        global_conv = signals["global_conv_counts"]
        max_conv = signals["max_conv_count"]
        user_conv = signals["user_conv_data"]
        fav_ids = signals["user_fav_ids"]
        user_cats = signals["user_categories"]
        now = _utc_now()

        scored = []
        for char in candidates:
            score = 0.0

            # --- Personalization & Admin Featured ---
            if char.is_featured:
                score += W_FEATURED

            if char.id in fav_ids:
                score += W_FAVORITE

            conv_info = user_conv.get(char.id)
            if conv_info:
                score += W_ANY_CONVERSATION
                if conv_info["is_active"]:
                    score += W_ACTIVE_CONVERSATION
                msg_bonus = min(conv_info["user_msg_count"] * W_MESSAGE_PER, W_MSG_CAP)
                score += msg_bonus

            # --- Category affinity ---
            if user_cats and char.category:
                if char.category == user_cats[0]:
                    score += W_CATEGORY_PRIMARY
                elif len(user_cats) > 1 and char.category == user_cats[1]:
                    score += W_CATEGORY_SECONDARY

            # --- Global popularity (normalized) ---
            char_conv_count = global_conv.get(char.id, 0)
            popularity_score = W_POPULARITY_MAX * (char_conv_count / max_conv)
            score += popularity_score

            # --- Freshness ---
            char_created = _ensure_utc(char.created_at)
            age_days = (now - char_created).days if char_created else 9999
            if age_days <= 30:
                score += W_FRESH_30D
            elif age_days <= 90:
                score += W_FRESH_90D

            # --- Recency suppression ---
            if char.id in recently_shown_ids:
                score += W_RECENCY_PENALTY

            # Deterministic tiebreaker using seed hash (no random())
            tiebreaker = hash(f"{seed}:{char.id}") % 10000

            scored.append((score, tiebreaker, char))

        # Sort: descending score, then tiebreaker for stability
        scored.sort(key=lambda x: (-x[0], x[1]))
        return scored

    # ------------------------------------------------------------------
    # Step 5: Exploration split
    # ------------------------------------------------------------------
    def _apply_exploration_split(
        self,
        scored: List[Tuple[float, int, Character]],
        page_size: int,
        exploration_pct: int,
    ) -> List[Character]:
        """
        Splits results into personalized (top-scored) and exploration (bottom-scored).
        Exploration uses deterministic selection (no random), choosing diverse
        under-served characters.
        """
        exploration_pct = max(0, min(50, exploration_pct))
        exploration_slots = max(0, round(page_size * exploration_pct / 100))
        personalized_slots = page_size - exploration_slots

        # Top personalized
        personalized = [item[2] for item in scored[:personalized_slots]]
        personalized_ids = {c.id for c in personalized}

        # Bottom exploration pool (lowest-scored, diverse categories)
        exploration_pool = [
            item[2] for item in scored[personalized_slots:]
            if item[2].id not in personalized_ids
        ]

        # Diversity: pick from different categories when possible
        selected_exploration: List[Character] = []
        seen_cats: Set[str] = {c.category for c in personalized}
        # First pass: prefer categories not in personalized
        for char in exploration_pool:
            if len(selected_exploration) >= exploration_slots:
                break
            if char.category not in seen_cats:
                selected_exploration.append(char)
                seen_cats.add(char.category)
        # Second pass: fill remaining slots from any category
        for char in exploration_pool:
            if len(selected_exploration) >= exploration_slots:
                break
            if char not in selected_exploration:
                selected_exploration.append(char)

        # Interleave: personalized first, exploration at the end
        return personalized + selected_exploration


async def record_impressions(
    db: AsyncSession,
    user_id: uuid.UUID,
    character_ids: List[uuid.UUID],
) -> None:
    """Upsert impression records for a user + list of character IDs.

    ON CONFLICT (user_id, character_id) → update last_seen_at.
    Uses raw SQL for efficient bulk upsert; no N+1.
    """
    if not character_ids:
        return

    now = _utc_now()

    # Build VALUES clause for bulk upsert
    # We use a parameterized approach compatible with both PostgreSQL and SQLite
    from sqlalchemy.dialects.postgresql import insert as pg_insert
    import sqlalchemy as sa

    dialect = db.bind.dialect.name if db.bind else "generic"

    if "postgres" in dialect.lower():
        # PostgreSQL ON CONFLICT DO UPDATE
        stmt = pg_insert(UserCharacterImpression).values(
            [
                {
                    "id": uuid.uuid4(),
                    "user_id": user_id,
                    "character_id": cid,
                    "last_seen_at": now,
                }
                for cid in character_ids
            ]
        )
        stmt = stmt.on_conflict_do_update(
            constraint="uq_user_character_impression",
            set_={"last_seen_at": now},
        )
        await db.execute(stmt)
    else:
        # SQLite fallback: individual upserts
        for cid in character_ids:
            existing_stmt = select(UserCharacterImpression).where(
                UserCharacterImpression.user_id == user_id,
                UserCharacterImpression.character_id == cid,
            )
            existing_result = await db.execute(existing_stmt)
            existing = existing_result.scalar_one_or_none()
            if existing:
                existing.last_seen_at = now
            else:
                db.add(UserCharacterImpression(
                    user_id=user_id,
                    character_id=cid,
                    last_seen_at=now,
                ))

    await db.commit()
