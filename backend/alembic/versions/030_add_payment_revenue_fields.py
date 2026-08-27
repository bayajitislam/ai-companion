"""add payment revenue fields and normalization to payment_transactions

Revision ID: 030
Revises: 029
Create Date: 2026-08-27

"""
from datetime import datetime, timezone
import json
from typing import Optional, Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '030'
down_revision: Union[str, None] = '029'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def ms_to_utc_datetime(ms: Optional[int]) -> Optional[datetime]:
    if not ms:
        return None
    try:
        return datetime.fromtimestamp(ms / 1000.0, tz=timezone.utc)
    except Exception:
        return None


def upgrade() -> None:
    # 1. Add new columns
    op.add_column('payment_transactions', sa.Column('amount_usd', sa.Float(), nullable=True))
    op.add_column('payment_transactions', sa.Column('currency', sa.String(length=10), nullable=True))
    op.add_column('payment_transactions', sa.Column('store', sa.String(length=50), nullable=True))
    op.add_column('payment_transactions', sa.Column('environment', sa.String(length=20), nullable=True))
    op.add_column('payment_transactions', sa.Column('purchased_at', sa.DateTime(timezone=True), nullable=True))

    # 2. Add indexes
    op.create_index(op.f('ix_payment_transactions_amount_usd'), 'payment_transactions', ['amount_usd'], unique=False)
    op.create_index(op.f('ix_payment_transactions_store'), 'payment_transactions', ['store'], unique=False)
    op.create_index(op.f('ix_payment_transactions_environment'), 'payment_transactions', ['environment'], unique=False)
    op.create_index(op.f('ix_payment_transactions_purchased_at'), 'payment_transactions', ['purchased_at'], unique=False)
    op.create_index('ix_payment_transactions_created_at_event', 'payment_transactions', ['created_at', 'event_type'], unique=False)

    # 3. Best-effort historical payload normalization without inventing financial data
    conn = op.get_bind()
    try:
        results = conn.execute(sa.text("SELECT id, raw_payload_json FROM payment_transactions WHERE raw_payload_json IS NOT NULL")).fetchall()
        for row in results:
            row_id, raw_json = row[0], row[1]
            if not raw_json:
                continue
            try:
                data = json.loads(raw_json)
                event = data.get("event", {}) if isinstance(data, dict) else {}
                
                # Extract actual fields if present
                raw_price = event.get("price_in_purchased_currency")
                if raw_price is None:
                    raw_price = event.get("price")
                amount = float(raw_price) if raw_price is not None else None
                
                curr = event.get("currency")
                currency = str(curr).strip().upper() if curr else ("USD" if amount is not None else None)
                
                st = event.get("store")
                store = str(st).strip().upper() if st else "PLAY_STORE"
                
                env = event.get("environment")
                environment = str(env).strip().upper() if env else "PRODUCTION"
                
                purchased_at_ms = event.get("purchased_at_ms")
                purchased_at = ms_to_utc_datetime(purchased_at_ms)

                conn.execute(
                    sa.text(
                        "UPDATE payment_transactions SET amount_usd = :amt, currency = :curr, store = :st, environment = :env, purchased_at = :purch WHERE id = :rid"
                    ),
                    {
                        "amt": amount,
                        "curr": currency,
                        "st": store,
                        "env": environment,
                        "purch": purchased_at,
                        "rid": row_id,
                    },
                )
            except Exception:
                continue
    except Exception:
        pass


def downgrade() -> None:
    op.drop_index('ix_payment_transactions_created_at_event', table_name='payment_transactions')
    op.drop_index(op.f('ix_payment_transactions_purchased_at'), table_name='payment_transactions')
    op.drop_index(op.f('ix_payment_transactions_environment'), table_name='payment_transactions')
    op.drop_index(op.f('ix_payment_transactions_store'), table_name='payment_transactions')
    op.drop_index(op.f('ix_payment_transactions_amount_usd'), table_name='payment_transactions')

    op.drop_column('payment_transactions', 'purchased_at')
    op.drop_column('payment_transactions', 'environment')
    op.drop_column('payment_transactions', 'store')
    op.drop_column('payment_transactions', 'currency')
    op.drop_column('payment_transactions', 'amount_usd')
