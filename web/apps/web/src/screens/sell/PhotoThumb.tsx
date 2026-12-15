import { useQuery } from "@tanstack/react-query";
import { ImageOff } from "lucide-react";
import { previewPhoto } from "./api";

/** A listing photo that is not public yet, shown to its maker or the reviewing coordinator. */
export function PhotoThumb({ id, alt, className = "size-20" }: { id: string; alt: string; className?: string }) {
  const q = useQuery({ queryKey: ["sell", "photo", id], queryFn: () => previewPhoto(id), staleTime: Infinity, gcTime: 600_000 });
  return q.data ? (
    <img src={q.data} alt={alt} className={`${className} rounded-md bg-white object-cover`} />
  ) : (
    <span aria-label={alt} className={`${className} grid place-items-center rounded-md bg-surface-sunken text-ink-muted`}>
      <ImageOff aria-hidden className="size-5" />
    </span>
  );
}
