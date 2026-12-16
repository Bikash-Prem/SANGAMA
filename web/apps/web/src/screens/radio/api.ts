/** Weekly radio: the server composes every sentence from fixed templates; the screen only shows and speaks them. */
import { z } from "zod/mini";
import { get } from "../../api/endpoints";

const Segment = z.looseObject({
  id: z.string(),
  title_en: z.string(),
  title_kn: z.string(),
  title_hi: z.string(),
  title_mr: z.string(),
  en: z.string(),
  kn: z.string(),
  hi: z.string(),
  mr: z.string(),
});
export const Bulletin = z.looseObject({
  week: z.string(),
  cluster: z.string(),
  label_en: z.string(),
  label_kn: z.string(),
  label_hi: z.string(),
  label_mr: z.string(),
  segments: z.array(Segment),
});
export type Bulletin = z.infer<typeof Bulletin>;

export const getRadio = (signal?: AbortSignal) => get("/v1/radio/weekly", Bulletin, signal);
