/** Sell on SANGAMA: applications, verification, listings with signed capacity, messages. */
import { z } from "zod/mini";
import { API_BASE, authHeaders, call, requestId } from "../../api/client";
import { errorFromResponse } from "../../api/errors";
import { get, parse } from "../../api/endpoints";

const enc = encodeURIComponent;
export const CONSENTS = ["passport", "photos", "signals"] as const;
export type ConsentItem = (typeof CONSENTS)[number] | "id_check";

export const Profile = z.looseObject({
  profile_id: z.string(),
  status: z.string(),
  step: z.number(),
  name: z.string(),
  village: z.string(),
  cluster_id: z.nullable(z.string()),
  craft_id: z.nullable(z.string()),
  years: z.nullable(z.number()),
  language: z.string(),
  weekly_capacity: z.nullable(z.number()),
  story: z.string(),
  status_reason: z.string(),
  maker_id: z.nullable(z.string()),
  consents: z.record(z.string(), z.nullable(z.boolean())),
  credential_ref: z.optional(z.string()),
  reference_person: z.optional(z.string()),
  id_type: z.optional(z.nullable(z.string())),
  proof: z.optional(z.looseObject({ work: z.array(z.string()), id: z.nullable(z.string()) })),
  phone_masked: z.optional(z.nullable(z.string())),
});
export type Profile = z.infer<typeof Profile>;

const Me = z.looseObject({
  profile: z.nullable(Profile),
  clusters: z.array(z.looseObject({ cluster_id: z.string(), name: z.string(), craft_id: z.string() })),
  crafts: z.array(z.looseObject({ craft_id: z.string(), name: z.string() })),
});

const Photo = z.looseObject({ photo_id: z.string(), status: z.string() });
const Capacity = z.looseObject({
  version: z.number(),
  qty: z.number(),
  ready_by: z.string(),
  floor_paise: z.number(),
  reserved: z.number(),
  remaining: z.number(),
});
export const Listing = z.looseObject({
  listing_id: z.string(),
  title: z.string(),
  description: z.string(),
  materials: z.string(),
  size: z.string(),
  mode: z.string(),
  capacity_per_week: z.nullable(z.number()),
  lead_time_days: z.number(),
  min_order: z.number(),
  status: z.string(),
  status_reason: z.string(),
  photos: z.array(Photo),
  capacity: z.nullable(Capacity),
});
export type Listing = z.infer<typeof Listing>;
const Shop = z.looseObject({ status: z.nullable(z.string()), status_reason: z.string(), listings: z.array(Listing) });

const Queue = z.looseObject({
  makers: z.array(Profile),
  listings: z.array(
    z.looseObject({
      listing_id: z.string(),
      title: z.string(),
      description: z.string(),
      materials: z.string(),
      size: z.string(),
      mode: z.string(),
      lead_time_days: z.number(),
      min_order: z.number(),
      maker: z.nullable(z.string()),
      village: z.nullable(z.string()),
      qty: z.nullable(z.number()),
      ready_by: z.nullable(z.string()),
      photos: z.array(Photo),
    }),
  ),
  photos: z.array(z.looseObject({ photo_id: z.string(), listing_id: z.string(), title: z.string() })),
});
export type Queue = z.infer<typeof Queue>;

const AdminListings = z.looseObject({
  items: z.array(
    z.looseObject({
      listing_id: z.string(),
      title: z.string(),
      status: z.string(),
      maker: z.nullable(z.string()),
      cluster_id: z.string(),
      qty: z.nullable(z.number()),
    }),
  ),
});
const AdminMakers = z.looseObject({ items: z.array(Profile) });
const Notes = z.looseObject({
  unread: z.number(),
  items: z.array(
    z.looseObject({ id: z.number(), kind: z.string(), text: z.string(), link: z.string(), read: z.boolean(), at: z.string() }),
  ),
});

export type ProfileFields = Partial<{
  name: string;
  village: string;
  cluster_id: string;
  craft_id: string;
  years: number;
  language: "kn" | "en";
  weekly_capacity: number;
  story: string;
  credential_ref: string;
  reference_person: string;
  id_type: "AADHAAR" | "PAN" | "VOTER" | "OTHER";
}>;
export type ListingInput = {
  title: string;
  description: string;
  materials: string;
  size: string;
  mode: "READY" | "MTO";
  capacity_per_week: number | null;
  lead_time_days: number;
  min_order: number;
  qty: number;
  ready_by: string;
  floor_paise: number;
  photo_ids: string[];
  confirm: boolean;
};

export const getMySell = (signal?: AbortSignal) => get("/v1/sell/me", Me, signal);
export const saveProfile = (fields: ProfileFields, step: number) =>
  call("PUT", "/v1/sell/profile", { body: { ...fields, step } }).then((r) => parse(Profile, r.data, "profile"));
export const saveConsents = (items: Partial<Record<ConsentItem, boolean>>) => call("PUT", "/v1/sell/consents", { body: items });
export const submitProfile = () => call("POST", "/v1/sell/submit").then((r) => parse(Profile, r.data, "profile"));

export const getQueue = (signal?: AbortSignal) => get("/v1/sell/queue", Queue, signal);
export const decideMaker = (id: string, body: Record<string, unknown>, key: string) =>
  call("POST", `/v1/sell/makers/${enc(id)}/decide`, { body, idempotencyKey: key });
export const reviewListing = (id: string, approve: boolean, reason: string) =>
  call("POST", `/v1/listings/${enc(id)}/review`, { body: { approve, reason } });
export const decidePhoto = (id: string, approve: boolean, reason: string) =>
  call("POST", `/v1/listings/photos/${enc(id)}/decide`, { body: { approve, reason } });

export const getAdminMakers = (signal?: AbortSignal) => get("/v1/sell/admin/makers", AdminMakers, signal);
export const getAdminListings = (signal?: AbortSignal) => get("/v1/sell/admin/listings", AdminListings, signal);
export const suspendMaker = (id: string, reason: string, key: string) =>
  call("POST", `/v1/sell/makers/${enc(id)}/suspend`, { body: { reason }, idempotencyKey: key });
export const reinstateMaker = (id: string, reason: string, key: string) =>
  call("POST", `/v1/sell/makers/${enc(id)}/reinstate`, { body: { reason }, idempotencyKey: key });
export const exportMaker = (id: string) => call("GET", `/v1/sell/admin/makers/${enc(id)}/export`).then((r) => r.data);

export const getMyShop = (signal?: AbortSignal) => get("/v1/listings", Shop, signal);
export const createListing = (body: ListingInput, key: string) =>
  call("POST", "/v1/listings", { body, idempotencyKey: key }).then((r) => parse(Listing, r.data, "listing"));
export const newCapacity = (id: string, body: { qty: number; ready_by: string; floor_paise: number; confirm: boolean }, key: string) =>
  call("POST", `/v1/listings/${enc(id)}/capacity`, { body, idempotencyKey: key }).then((r) => parse(Listing, r.data, "listing"));
export const listingAction = (id: string, action: "pause" | "resume" | "archive") =>
  call("POST", `/v1/listings/${enc(id)}/${action}`).then((r) => parse(Listing, r.data, "listing"));

export const getNotifications = (signal?: AbortSignal) => get("/v1/notifications", Notes, signal);
export const readNotifications = () => call("POST", "/v1/notifications/read");

const Uploaded = z.looseObject({ photo_id: z.string(), status: z.string() });
/** Raw image body (not JSON), so it goes past `call`; same auth and error handling. */
export async function uploadListingPhoto(blob: Blob): Promise<z.infer<typeof Uploaded>> {
  const res = await fetch(API_BASE + "/v1/listings/photos", {
    method: "POST",
    headers: { "X-Request-Id": requestId(), "Content-Type": blob.type || "image/jpeg", ...authHeaders() },
    body: blob,
    credentials: "include",
  });
  if (!res.ok) throw await errorFromResponse(res);
  return parse(Uploaded, await res.json(), "photo");
}

/** A photo that is not public yet: fetched with the sign-in headers and shown from a blob URL. */
export async function previewPhoto(id: string): Promise<string> {
  const res = await fetch(API_BASE + `/v1/listings/photos/${enc(id)}/preview`, { headers: authHeaders(), credentials: "include" });
  if (!res.ok) throw await errorFromResponse(res);
  return URL.createObjectURL(await res.blob());
}

/** Proof photos for the in-person check. WORK: the workshop; ID: one identity document (deleted after the decision). */
export async function uploadProof(kind: "WORK" | "ID", blob: Blob): Promise<{ proof_id: string }> {
  const res = await fetch(API_BASE + `/v1/sell/proof?kind=${kind}`, {
    method: "POST",
    headers: { "X-Request-Id": requestId(), "Content-Type": blob.type || "image/jpeg", ...authHeaders() },
    body: blob,
    credentials: "include",
  });
  if (!res.ok) throw await errorFromResponse(res);
  return (await res.json()) as { proof_id: string };
}
export const deleteProof = (id: string) => call("DELETE", `/v1/sell/proof/${enc(id)}`);

/** The coordinator opens a proof photo (each open is logged on the server). */
export async function viewProof(id: string): Promise<string> {
  const res = await fetch(API_BASE + `/v1/sell/proof/${enc(id)}/view`, { headers: authHeaders(), credentials: "include" });
  if (!res.ok) throw await errorFromResponse(res);
  return URL.createObjectURL(await res.blob());
}
