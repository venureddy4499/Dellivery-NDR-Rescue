# Dellivery NDR rescue | Pilot discovery

Based on the client brief, kick-off transcript and pilot pack v1.1. This is a plan, not a report of live results.

## Who needs what?

A customer needs a quick way to fix a missed delivery in a familiar language. Today a 40-person desk in Gurugram calls from a spreadsheet. About 18% of COD shipments fail on attempt one, and staff reach about 35% of customers. A late call can arrive after the return decision. Each return costs the brand ₹150–200. Agents need a queue and a clear handover. Couriers need one accurate instruction per decision. Brand and operations leads need cost and delivery outcomes.

## What should we build first?

The 2,000 sample NDRs include 757 unreachable customers, 462 address issues, 270 later delivery requests, 266 refusals and 245 cash issues. A new slot can help the two time-related groups, together 51.35% of the sample. They are not guaranteed rescues. For the 613 missing language preferences, start in simple English with language choices and follow the reply.

Poll the transport management system (TMS) because webhooks can be lost. Deduplicate by tenant and NDR. Check opt-out before outreach. Offer a WhatsApp-style web chat in English, Hindi, Hinglish and Tamil. Confirm the proposed change before writing. Offer only today through three days ahead in India, excluding Sundays. Confirm same-day slot cutoffs with ops. Require house, street, city, landmark and a serviceable six-digit PIN for address changes. TMS sends prepaid links. Confirm a clear refusal before recording return to origin (RTO). End abusive chats politely.

Proposed timing for review with the desk — remind once after 30 minutes of silence, then hand over at 60 minutes. Human takeover pauses automation. STOP immediately blocks further outreach and triggers the TMS opt-out. The samples expect one acknowledgement, while the brief forbids further messages. Confirm that exception with legal before enabling it. No live payments, refunds, discounts, free-delivery promises, voice calls or production WhatsApp integration in the first release.

## What counts as success?

Measure unique pilot shipments by brand, reason and language. Compare with a matched group using the current calling process. Track pending outcomes separately.

| Measure | Definition and target |
| --- | --- |
| First contact | Share of eligible NDRs with a first outbound message within 30 minutes of failure. Aim for 100%. Count replies separately. |
| RTO rate | Final returns divided by eligible shipments in a completed pilot cohort. Confirm the baseline denominator with ops. Target below 24% from 31% in four weeks. |
| Re-attempt success | Actual deliveries divided by completed re-attempts. Target above 70%. A booking alone does not count. |
| Resolution time | Median from failed attempt to confirmed outcome, under two hours. Report unresolved backlog too. |
| Rescue and cost | Delivered after intervention divided by contacted shipments. Report accepted fixes separately while delivery data is missing. Divide chat, model, hosting and staff costs by verified rescues. Review above ₹10 and report unavailable if none. |

## What could go wrong?

A lost response can hide a successful write. Save a unique action ID before sending, retry with that same key and reconcile the timeline before any replacement action. If a booking is wrong, pause the bot, check what the courier sees, alert ops and reconfirm with the customer. Keep phone numbers, addresses and keys out of logs and external model prompts. In week one audit duplicate bookings, opt-out breaches, first contact delays, bad PINs, manual handovers and incorrect confirmations daily.
