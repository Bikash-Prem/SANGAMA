import { z } from "zod";

/**
 * Public craft passport, as served by GET /p/{pid}.json (passport/service.py).
 * Optional fields are absent unless the maker consented (first_name, story) or recorded audio
 * with voice consent (voice_clip, subtitles). Unknown fields pass through.
 */

/** A timed caption cue. The API sends subtitles as plain text today; cues are accepted if it ever sends them. */
export const Cue = z.object({ start: z.number(), end: z.number(), text: z.string() }).passthrough();
export type Cue = z.infer<typeof Cue>;

export const PassportMaker = z
  .object({
    maker: z.string(),
    first_name: z.string().nullish(),
    story: z.string().nullish(),
    story_proof: z.string().nullish(),
    voice_clip: z.string().nullish(),
    subtitles: z.union([z.string(), z.array(Cue)]).nullish(),
  })
  .passthrough();
export type PassportMaker = z.infer<typeof PassportMaker>;

export const Passport = z
  .object({
    passport_id: z.string(),
    craft: z.string().nullish(),
    state: z.string(),
    issued: z.string(),
    claims: z.array(z.object({ claim: z.string(), proof: z.string() }).passthrough()).default([]),
    stages: z
      .array(z.object({ maker: z.string(), stage: z.string(), first_reported: z.string(), proof: z.string() }).passthrough())
      .default([]),
    makers: z.array(PassportMaker).default([]),
    proof_levels: z.array(z.string()).default(["maker-stated", "ledger-recorded", "photo-checked", "credential-verified"]),
    audit: z.object({ events: z.number(), chain_head: z.string().nullish() }).passthrough().nullish(),
  })
  .passthrough();
export type Passport = z.infer<typeof Passport>;

/** The voice clip index from "/p/{pid}/voice/{n}". */
export function clipIndex(url: string): number | null {
  const m = /\/voice\/(\d+)\/?$/.exec(url);
  return m ? Number(m[1]) : null;
}
