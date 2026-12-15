import "./strings";
import { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";
import { Check } from "lucide-react";
import { useAction } from "../../api/useAction";
import { Button } from "../../components/Button";
import { Textarea } from "../../components/Field";
import { CardSkeleton } from "../../components/Skeleton";
import { getSellerReviews, replyReview, type Review } from "./api";
import { ReviewCard } from "./Reviews";

function Reply({ r }: { r: Review }) {
  const { t } = useTranslation();
  const qc = useQueryClient();
  const [text, setText] = useState("");
  const act = useAction<void, unknown>({
    run: (_a, key) => replyReview(r.id, text.trim(), key),
    onSuccess: () => void qc.invalidateQueries({ queryKey: ["reviews", "seller"] }),
  });
  if (r.reply) return null;
  return (
    <div className="mb-3 rounded-md bg-surface-sunken p-3">
      <Textarea
        label={t("reviews.reply.label")}
        helper={t("reviews.reply.help")}
        maxLength={500}
        value={text}
        onChange={(e) => setText(e.target.value)}
      />
      <Button
        size="sm"
        className="mt-2"
        pending={act.pending}
        pendingLabel={t("reviews.sending")}
        disabledReason={text.trim().length >= 2 ? null : t("reviews.reply.label")}
        onClick={() => void act.run()}
      >
        {t("reviews.reply.send")}
      </Button>
      {act.error && (
        <p role="alert" className="mt-2 text-danger">
          {act.error.message}
        </p>
      )}
    </div>
  );
}

/** On the maker's shop page: reviews of her products, with one public reply each. She cannot hide or delete them. */
export function SellerReviews() {
  const { t } = useTranslation();
  const q = useQuery({ queryKey: ["reviews", "seller"], queryFn: ({ signal }) => getSellerReviews(signal) });
  return (
    <section aria-labelledby="sr-h" className="mt-8">
      <h2 id="sr-h" className="text-h3 font-semibold text-ink">
        {t("reviews.seller.title")}
      </h2>
      <p className="text-sm text-ink-muted">{t("reviews.seller.note")}</p>
      {q.isPending ? (
        <CardSkeleton lines={2} />
      ) : q.isError ? (
        <p role="alert" className="text-danger">
          {t("reviews.error")}
        </p>
      ) : q.data.length === 0 ? (
        <p className="mt-3 text-ink-muted">{t("reviews.none")}</p>
      ) : (
        <ul className="mt-2 divide-y divide-line">
          {q.data.map((r) => (
            <li key={r.id} className="py-2">
              <p className="text-sm font-semibold text-ink">{r.product_title}</p>
              <ul>
                <ReviewCard r={r} canReport={false} />
              </ul>
              <Reply r={r} />
              {r.reply && (
                <p className="flex items-center gap-1.5 text-sm text-live-ink">
                  <Check aria-hidden className="size-4" />
                  {t("reviews.reply.done")}
                </p>
              )}
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
