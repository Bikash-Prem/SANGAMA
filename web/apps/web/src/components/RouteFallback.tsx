import { Loading, Skeleton } from "./Skeleton";

export function RouteFallback() {
  return (
    <Loading label="Loading page" className="mx-auto max-w-5xl space-y-4 px-6 py-16">
      <Skeleton shape="title" />
      <Skeleton className="w-4/5" />
      <Skeleton className="w-3/5" />
    </Loading>
  );
}
