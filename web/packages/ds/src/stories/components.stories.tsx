import type { Meta, StoryObj } from "@storybook/react-vite";
import { Button } from "../components/Button";
import { CapacityBand } from "../components/CapacityBand";
import { Field } from "../components/Field";
import { NumberPad } from "../components/NumberPad";
import { SpeakButton } from "../components/SpeakButton";
import { OnTimeChance, ProofBadge, StatusPill } from "../components/Status";
import { EmptyState, ErrorState, Loading, OfflineBanner } from "../components/States";
import { LanguageToggle, Stepper } from "../components/Stepper";

/* Synthetic example data only. */

const meta: Meta = { title: "SANGAMA" };
export default meta;
type S = StoryObj;

export const ButtonPrimary: S = { render: () => <Button>Send request</Button> };
export const ButtonVariants: S = {
  render: () => (
    <div className="flex flex-wrap gap-3">
      <Button>Accept quote</Button>
      <Button variant="secondary">Choose a later date</Button>
      <Button variant="quiet">Cancel</Button>
      <Button busy>Sending</Button>
      <Button size="maker">ಒಪ್ಪುತ್ತೇನೆ</Button>
    </div>
  ),
};

export const CapacityPartial: S = {
  render: () => (
    <CapacityBand
      total={300}
      size="hero"
      summary="Firm 240 of 300. 60 still being sourced."
      segments={[
        { label: "Maker 1", qty: 60 },
        { label: "Maker 2", qty: 60 },
        { label: "Maker 3", qty: 60 },
        { label: "Maker 4", qty: 60 },
      ]}
    />
  ),
};
export const CapacityFull: S = {
  render: () => (
    <CapacityBand
      total={300}
      summary="All 300 pieces signed by 5 makers."
      segments={[1, 2, 3, 4, 5].map((i) => ({ label: `Maker ${i}`, qty: 60 }))}
    />
  ),
};
export const CapacityReplanning: S = {
  render: () => (
    <CapacityBand
      total={300}
      summary="Firm 240. A replacement maker is confirming 60."
      segments={[...[1, 2, 3, 4].map((i) => ({ label: `Maker ${i}`, qty: 60 })), { label: "Maker 6", qty: 60, confirmed: false }]}
    />
  ),
};

export const FieldStates: S = {
  render: () => (
    <div className="flex max-w-md flex-col gap-4">
      <Field label="How many pieces" hint="Whole pieces, up to 100,000" inputMode="numeric" />
      <Field label="Deliver by" type="date" error="Pick a date at least a week from today" />
    </div>
  ),
};

export const MakerNumberPad: S = {
  render: () => (
    <div className="max-w-sm">
      <NumberPad label="ಎಷ್ಟು ತುಣುಕುಗಳು?" speakPrefix="ತುಣುಕುಗಳು" unit="ತುಣುಕು" confirmLabel="ಸರಿ" clearLabel="ಅಳಿಸಿ" onConfirm={() => {}} />
    </div>
  ),
};

export const Speak: S = { render: () => <SpeakButton text="60 ತುಣುಕುಗಳು, 21 ಡಿಸೆಂಬರ್ ಒಳಗೆ" lang="kn" /> };

export const Statuses: S = {
  render: () => (
    <div className="flex flex-wrap gap-2">
      {(["SOURCING", "QUOTED", "APPROVED", "IN_PRODUCTION", "QUALITY_CHECK", "RE_PLANNING", "SETTLED", "LAPSED"] as const).map((s) => (
        <StatusPill key={s} state={s}>
          {s.replace("_", " ").toLowerCase()}
        </StatusPill>
      ))}
    </div>
  ),
};

export const Proofs: S = {
  render: () => (
    <ul className="flex flex-col gap-2">
      <li>
        <ProofBadge proof="maker-stated" label="Maker stated" />
      </li>
      <li>
        <ProofBadge proof="ledger-recorded" label="Recorded in the ledger" />
      </li>
      <li>
        <ProofBadge proof="photo-checked" label="Photo checked" />
      </li>
      <li>
        <ProofBadge proof="credential-verified" label="Credential verified" />
      </li>
    </ul>
  ),
};

export const OnTime: S = {
  render: () => (
    <OnTimeChance
      p={0.82}
      words={(p) => `About ${p} in 100 orders like this arrive complete and on time.`}
      assumed="Estimate from each maker's delivery record (ASSUMED model). Not a promise."
    />
  ),
};

export const States: S = {
  render: () => (
    <div className="flex max-w-lg flex-col gap-6">
      <EmptyState
        title="No orders yet"
        body="Tell us what you need and we will ask the makers."
        action={<Button>Start a request</Button>}
      />
      <ErrorState
        title="We could not load this order"
        detail="The connection dropped. Your request is saved."
        traceId="a1b2c3"
        onRetry={() => {}}
      />
      <Loading label="Loading order" />
      <OfflineBanner message="You are offline. Check-ins will be sent when you are back online." />
    </div>
  ),
};

export const Wizard: S = { render: () => <Stepper label="Request steps" current={1} steps={["Design", "Quantity and date", "Review"]} /> };
export const Language: S = {
  render: () => <LanguageToggle lang="kn" onChange={() => {}} labels={{ kn: "ಕನ್ನಡ", en: "English", group: "Language" }} />,
};
