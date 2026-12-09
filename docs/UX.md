# SANGAMA UX

Personas, key journeys, information architecture and the usability-test script. The personas are design hypotheses built from the brief, not interview findings. Replace them with what the five-and-five sessions below actually show.

## Personas (hypotheses)

**Lakshmi, maker (Channapatna).** Lacquers toys at home between other work, often in stages with relatives. She reads Kannada slowly and English hardly at all. Her phone is a low-cost Android (sometimes a feature phone) with prepaid data that runs out mid-month. Today a middleman sets her price and pays late. She wants to know what she agreed to, that nobody can commit her to more, and when she will be paid. She will hang up on anything that feels like a trap.

**Ravi, buyer (corporate gifting).** Buys 200 to 2,000 pieces for festivals with a hard date. He cares about whether it will arrive on time, whether the claims are true (he has been burnt by fake "handmade"), and invoices. He uses a laptop at work and a phone in between.

**Shobha, coordinator (cluster field lead).** Knows every maker by name and visits homes. She registers makers, explains consent, and chases late lots. She uses a mid-range Android, a shared laptop at the cluster office, and works on patchy 3G.

**Admin (platform operations).** Configures clusters, crafts and fees, handles data requests and incidents. Uses a desktop.

## Principles that came out of the personas

1. **Voice and keypad first for makers.** Everything a maker must do works on a phone call: signing, approving, reporting progress. The web app is a convenience, not a requirement.
2. **Numbers are spoken and shown.** Every number is read back and confirmed on the keypad, and every maker screen has a Listen button.
3. **One action per screen** for makers, with 72 px targets (never below 48 px anywhere).
4. **Never imply a promise the guard has not made.** Buyers see "firm 240 of 300, 60 still being sourced", never "on its way". The on-time chance is shown as "about N in 100", with the ASSUMED model named.
5. **Say how each claim is known.** Passport claims carry a proof level. Labels appear only with a credential.
6. **Errors give direction.** Each error says what happened and what to do, with a reference code for support.

## Key journeys

| # | Who | Journey | Main channel | Success looks like |
|---|-----|---------|-------------|--------------------|
| J1 | Maker | Missed call, then callback, then sign a commitment (qty, date, least price) by keypad | IVR | Mandate signed in under 4 minutes; she can repeat back what she agreed |
| J2 | Maker | Hear and approve (or decline) her share of an order | IVR or maker app | She can say the qty, date and pay per piece; declining feels safe |
| J3 | Maker | Report progress per stage | IVR, maker app (works offline) | Counts recorded; offline entries reach the server once data returns |
| J4 | Maker | Check the market: demand band, past price range (k≥5), her own floor | Maker app | She understands the range is past sales, not advice |
| J5 | Buyer | Request 300 pieces in 3 steps | Portal | Request sent in under 2 minutes |
| J6 | Buyer | Understand partial cover, then pick split / later / smaller | Portal | He can explain "240 firm, 60 sourcing" and choose |
| J7 | Buyer | Read the quote, the on-time chance and the assumptions; accept | Portal | He can say what the percentage means and what it is not |
| J8 | Coordinator | Close a sourcing gap: see suggestions, call makers, re-quote | Portal + phone | Gap closed without promising anything the guard refused |
| J9 | Coordinator | Withdrawal: re-plan, replacement approves | Portal | Kept makers untouched; withdrawn maker paid for finished stages |
| J10 | Coordinator | Quality review: flags, then PASS / REWORK / REPLACE | Portal | Decision recorded with the check; no pay cut without her approval |
| J11 | Anyone | Scan the QR, read the craft passport | Public page | They can tell which claims are maker-stated vs checked |

## Information architecture

```
Maker app (Kannada first, PWA, <150 KB)
  Home: My work (approvals) | Report progress | Market
  My work -> one order per screen -> I agree / No -> done
  Report progress -> stage 1 count -> stage 2 count -> ... -> saved / queued offline
  Market -> demand band, past price range or "not enough sales", her floor (hers only)
  Footer: language, missed-call number for no-data fallback

Portal
  Sign in (OTP; demo sign-in only on dev deployments)
  Buyer:        Orders | New request (Design -> Quantity and date -> Review) | Order (live status, quote, options, ask)
  Coordinator:  Order board (columns by state) | Order desk (lines, gap, suggestions, actions, audit trail)
                | Quality review | Makers
  Admin:        Settings (clusters and fees, craft schemas, pilot measures, audit check, data requests)

Public
  /p/{id}  craft passport (no JavaScript), /p/{id}/qr.svg
```

## Screen states (every screen)

- **Loading:** skeleton lines with a screen-reader status. Never a spinner with no text.
- **Empty:** an invitation to act ("No orders yet. Tell us what you need.").
- **Error:** what happened, how to fix it, a reference (trace id), and Try again.
- **Offline:** a banner. The maker app queues check-ins and says "will be sent when you are back online". The portal says changes will be sent.

## Accessibility

- WCAG 2.1 AA. Contrast is measured in `web/packages/ds/src/ds.test.tsx`; axe runs in component tests and in Playwright on every main page.
- Mint (1.2:1) and orange (2.7:1) fail as text on cream, so they are used only as fills or markers. Navy on orange (4.1:1) is used only for large text.
- Keyboard: a skip link, visible 3 px focus ring, native controls, `aria-current` on steps and navigation.
- Reduced motion: all transitions collapse to 1 ms under `prefers-reduced-motion`.
- Screen readers: the capacity band has a text summary in its `aria-label` and caption. Colour never carries meaning alone.

## Usability-test script

Run in the cluster (makers) and remotely (buyers). Five of each finds most severe problems. Record with consent; store recordings under the consent ledger's "voice" purpose and delete after analysis.

### Makers (5 sessions, 30 minutes, in Kannada, at home or the cluster office)

Before you start: read the consent script aloud. Explain that we are testing the phone, not them, and that they can stop at any time. Use a test phone number and synthetic orders only. Pay for their time at the cluster's day rate (ASSUMED: set by the coordinator).

1. **Warm-up (3 min).** "How do you hear about new orders today? How do you agree on the price?"
2. **J1 by phone (8 min).** "Give a missed call to this number. When it calls back, tell it you can make 40 toys in about three weeks, at least ₹180 each." Observe whether she understands the read-back and presses 1. Then ask: "What did you just agree to? Can anyone make you do more?"
   - Watch for: confusion at the price prompt ("is this what I get or the least?"), and whether she trusts the keypad confirmation over her voice.
3. **J2 (5 min).** Place a synthetic order for her. "Your phone will ring with an order. Decide whether to take it." Ask afterwards: "If you said no, what would happen?" (Expected: no penalty.)
4. **J3 in the app, offline (6 min).** Turn on flight mode. "Tell the app you finished turning 20 pieces." Turn data back on and show the count arriving. Ask: "Did it send? How do you know?"
5. **J4 (4 min).** "Look at the Market screen. What does this tell you?" Probe whether she reads the range as a recommended price, which it must not be.
6. **Wrap-up (4 min).** "What would stop you using this? What would you tell another maker about it?"

Measures: task success (yes / with help / no), time on J1, errors per prompt, and whether she can restate her commitment (yes/no). A flag for redesign is any task that fewer than 4 of 5 complete without help.

### Buyers (5 sessions, 30 minutes, remote, screen shared)

Use a dev deployment with demo sign-in. All data is synthetic. Say so before you start.

1. **Context (3 min).** "Tell me about the last bulk order of handcrafted goods you placed. What went wrong?"
2. **J5 (5 min).** "Request 300 lacquered rattles for a date about a month away."
3. **J6 (7 min).** The order shows "Firm 240 of 300. 60 still being sourced." Ask: "What does this mean? What would you do?" Then: "What does 'take the firm pieces now' do?"
4. **J7 (8 min).** Move the order to QUOTED. "Would you accept this quote? What does the on-time number mean? What is it based on?" Probe whether they read it as a guarantee (it is not).
5. **J11 (4 min).** Open a passport. "Which of these claims would you repeat to your client? Why?" Check whether the proof levels are understood.
6. **Wrap-up (3 min).** "What would you need to see before paying a real deposit?"

Measures: task success, time on J5, correct interpretation of partial cover (yes/no), on-time chance (yes/no), and proof levels (yes/no). Any interpretation that fewer than 4 of 5 get right becomes a copy or design change before the pilot.

### After the sessions

Synthesise within a week. Update the personas above with what was found and date the change. Turn the top 5 issues into tickets, and re-test changed flows with at least 2 new participants.
