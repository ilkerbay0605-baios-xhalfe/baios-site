---
kimlik: gizlilik
dil: en
slug: gizlilik.html
baslik: Privacy and Terms
ozet: Privacy notice of Baios Teknoloji Limited Şirketi, what Xhalfe stores locally, terms of use.
durum: taslak
kaynak:
  - baios site_2026_12_01/kvkk_SENTEZ_2026_12_01.md §1 closing sentence + §2 correction list
  - baios site_2026_12_01/kvkk_mevcut_kabuller_envanteri.md (K1, K4, K8, K13, K15-K20)
  - İlker 2026-12-02 (KM brief change; legal name Baios Teknoloji Limited Şirketi, address Gaziantep, Türkiye)
  - baios mail 20261201T2231Z-baios-a45286a7 (km-074 legal ruling; items 1, 2, 3, 5, 7 translated, legal meaning unchanged)
  - EV:19, EV:39 (previous en/gizlilik.html text, 2026-10-22); "What is stored locally" translated from the TR page
eslesik: tr/gizlilik.html.md
sablon: metin
sira: 6
menu: Privacy
guncelleme: 2026-12-02
---

Last updated: 2026-12-02

## Data controller

The data controller is **Baios Teknoloji Limited Şirketi** (Gaziantep, Türkiye). For contact and data protection (KVKK) requests: [baios@baios.dev](mailto:baios@baios.dev)

Xhalfe runs in your own environment; Baios has no server for it. The channels you set up (LLM, Telegram, accounting, search) carry your data to that provider with your own key. Baios is responsible only for the data created when you visit this site and when you contact us.

When you install the Baios factory in your own environment, you are the data controller of the personal data processed there. Baios Teknoloji does not access this data and is neither a data controller nor a data processor with respect to it. You choose the data that goes to the language model provider you set up; if you choose a provider abroad, the data goes abroad.

## Cookies and tracking

This site sets no cookies and runs no analytics or tracking tools. The site is hosted on GitHub Pages; the host may keep access logs (IP address, date) to operate and protect the site.

## Contact form and e-mail

The name, e-mail, topic and message you send through the form are processed only to respond to your request and on the legal basis of KVKK Art. 5(2)(f) (legitimate interest of the data controller); they are not used for marketing.

Form messages are transmitted through Cloudflare (USA) infrastructure and stored on the servers of our e-mail host, Migadu-Mail GmbH (Switzerland).

Form messages are kept for at most 2 years after your request is concluded and are then deleted.

## What is stored locally

Xhalfe runs **on your own computer**. The following is kept in `~/.baios/` with permissions that **only you can read** (`0600`). Only the part needed for the task at hand (including what it needs to recognise you) is sent, at that moment only, to the model provider you chose.

| What | Example | Where |
|---|---|---|
| **Your identity** | name, e-mail address, display name | `config.json`, `profiles/` |
| **Your preferences** | language, tone, notification channel, voice | `config.json`, `profiles/` |
| **Your work** | calendar, to-dos, notes, chat history | `*.db`, `context/` |
| **Your access keys** | service keys, connection tokens | **encrypted vault** (`vault.enc`) |

Access keys are kept in the encrypted vault; identity and preference data is plain text, because the assistant has to read it to recognise you.

**Deletion:** you can permanently delete your identity data at any time (`DELETE /api/profile/identity`); your preferences and work are kept. There are separate deletion endpoints for learned personal facts, chat history and inferences (`/api/profile/facts`, `/api/profile/conversations`, `/api/profile/learns`). Today these deletions are done through the local API; there is no one-click button in the interface yet.

## Third-party connections

When you connect Xhalfe to a third-party service (for example an accounting or business management service), access to that service happens on your machine, with your key.

The İşbaşı authorisation return passes through a static page served via GitHub Pages (USA); the authorisation code is passed from this page only to your own browser, Baios does not record this code; GitHub's own access logs are subject to GitHub's privacy policy.

## Your rights under KVKK (Art. 11)

You can exercise your rights to access, correct and delete your personal data and to object to its processing by writing to [baios@baios.dev](mailto:baios@baios.dev). Your request is answered within 30 days at the latest.

## Terms of use and disclaimer

- Xhalfe is an **early version**; features are under development and may change.
- Outputs produced by Xhalfe (summaries, drafts, analyses, calculations) are **for information only**; they do not replace legal, financial or accounting advice. Consult a qualified expert before any use with financial or legal consequences.
- Baios provides Xhalfe "as is"; use is at the user's own responsibility.

[Home →](/en/)
