import { z } from "zod/mini";

/**
 * Public craft passport, as served by GET /p/{pid}.json (passport/service.py).
 * Optional fields are absent unless the maker consented (first_name, story) or recorded audio
 * with voice consent (voice_clip, subtitles). Unknown fields pass through.
 */

/** A timed caption cue. The API sends subtitles as plain text today; cues are accepted if it ever sends them. */
export const Cue = z.looseObject({ start: z.number(), end: z.number(), text: z.string() });
export type Cue = z.infer<typeof Cue>;

export const PassportMaker = z.looseObject({
    maker: z.string(),
    first_name: z.nullish(z.string()),
    story: z.nullish(z.string()),
    story_proof: z.nullish(z.string()),
    voice_clip: z.nullish(z.string()),
    subtitles: z.nullish(z.union([z.string(), z.array(Cue)])),
  });
export type PassportMaker = z.infer<typeof PassportMaker>;

export const Passport = z.looseObject({
    passport_id: z.string(),
    craft: z.nullish(z.string()),
    state: z.string(),
    issued: z.string(),
    claims: z._default(z.array(z.looseObject({ claim: z.string(), proof: z.string() })), []),
    stages: z._default(z
      .array(z.looseObject({ maker: z.string(), stage: z.string(), first_reported: z.string(), proof: z.string() })), []),
    makers: z._default(z.array(PassportMaker), []),
    proof_levels: z._default(z.array(z.string()), ["maker-stated", "ledger-recorded", "photo-checked", "credential-verified"]),
    audit: z.nullish(z.looseObject({ events: z.number(), chain_head: z.nullish(z.string()) })),
  });
export type Passport = z.infer<typeof Passport>;

/** The voice clip index from "/p/{pid}/voice/{n}". */
export function clipIndex(url: string): number | null {
  const m = /\/voice\/(\d+)\/?$/.exec(url);
  return m ? Number(m[1]) : null;
}
