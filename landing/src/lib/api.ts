import { APP_CONFIG } from "./config";

export interface ApiCharacter {
  id: string;
  name: string;
  title?: string;
  tagline?: string;
  description?: string;
  system_prompt?: string;
  greeting?: string;
  avatar_url?: string;
  banner_url?: string;
  personality_tags?: string[];
  relationship_status?: string;
  category?: string;
  accent_color?: string;
  access_level?: string;
  is_featured?: boolean;
}

export interface PaginatedCharactersResponse {
  items: ApiCharacter[];
  total_count?: number;
  next_cursor?: string | null;
  has_more?: boolean;
}

/**
 * Fetch list of character categories from FastAPI backend.
 */
export async function getCharacterCategories(): Promise<string[]> {
  try {
    const res = await fetch(`${APP_CONFIG.apiUrl}/characters/categories`, {
      cache: "no-store",
    });
    if (res.ok) {
      const data = await res.json();
      if (Array.isArray(data) && data.length > 0) {
        return data;
      }
    }
  } catch (err) {
    console.warn("Failed to load categories from backend:", err);
  }
  return ["All"];
}

/**
 * Fetch characters from FastAPI backend with pagination and category filter.
 */
export async function getPublicCharacters(params?: {
  limit?: number;
  category?: string;
  cursor?: string;
}): Promise<PaginatedCharactersResponse> {
  try {
    const url = new URL(`${APP_CONFIG.apiUrl}/characters`);
    url.searchParams.set("limit", String(params?.limit || 10));
    if (params?.category && params.category !== "All" && params.category !== "Popular") {
      url.searchParams.set("category", params.category);
    }
    if (params?.cursor) {
      url.searchParams.set("cursor", params.cursor);
    }

    const res = await fetch(url.toString(), {
      cache: "no-store",
    });

    if (res.ok) {
      const data = await res.json();
      const items: ApiCharacter[] = data.items || data.characters || (Array.isArray(data) ? data : []);
      return {
        items,
        total_count: data.total_count || items.length,
        next_cursor: data.next_cursor || null,
        has_more: Boolean(data.has_more || data.next_cursor),
      };
    }
  } catch (err) {
    console.error("Failed to load public characters from backend:", err);
  }

  return { items: [], has_more: false, next_cursor: null };
}
