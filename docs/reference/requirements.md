---
status: current
last_reviewed: 2026-12-21
---

# Requirements

Source: the owner's requirements sheet v3 (FO = functional, NFO = non-functional). Text is verbatim
Dutch from the source; everything else in this repository is English.
Where a target is met, changed or deferred is in [coverage](coverage.md).

## FO

| ID | Categorie | Functie / Requirement | Beschrijving | Prioriteit | Fase | Tier |
|---|---|---|---|---|---|---|
| FO-001 | Connectoren & Bronnen | Nextcloud-connector (Read-only) | Koppelen met Nextcloud-omgevingen via WebDAV / API met uitsluitend leesrechten. Geen limiet op het aantal bronnen. | Must | MVP | Alle tiers |
| FO-002 | Connectoren & Bronnen | SharePoint / M365-connector (Read-only) | Koppelen met SharePoint Online en OneDrive via Microsoft Graph API (read-only scopes). | Must | MVP | Alle tiers |
| FO-003 | Connectoren & Bronnen | Google Drive / Workspace-connector | Koppelen met Google Drive via OAuth 2.0 (drive.readonly) voor mappen en Google Docs/Sheets. | Must | MVP | Alle tiers |
| FO-004 | Connectoren & Bronnen | Handmatige bestandsupload | Ondersteuning voor losse uploads (PDF, DOCX, XLSX, TXT, MD) voor offline 'papierwinkel'. | Must | MVP | Alle tiers |
| FO-005 | Connectoren & Bronnen | Selectief mappen/paden includeren | Gebruiker kan specifieke mappen excluderen (bijv. privé-/archiefmappen) om tokens en ruis te beperken. | Should | MVP | Alle tiers |
| FO-006 | Indexering & Deduplicatie | Bron-tagging & metadata-extractie | Elk ingelezen document krijgt tags: bron, pad, bestandsnaam, laatst gewijzigd, auteur en bestandsgrootte. | Must | MVP | Alle tiers |
| FO-007 | Indexering & Deduplicatie | Deduplicatie & versieherkenning | Herkennen van dubbele of bijna-identieke documenten verspreid over verschillende bronnen en signaleren van versieverschillen. | Must | MVP | Alle tiers |
| FO-008 | Indexering & Deduplicatie | Documentclustering op onderwerp | Automatisch groeperen van documenten per thema (bijv. Informatiebeveiliging, HR, Klachtenprocedure). | Should | MVP | Alle tiers |
| FO-009 | Landscape & Analyse | Landscape discovery (beleidsinventarisatie) | AI vat per onderwerp samen: 'Wat zegt de organisatie dat ze doet?' met directe bronverwijzing. | Must | MVP | Alle tiers |
| FO-010 | Landscape & Analyse | Interne inconsistentie-check | Vergelijken van documenten onderling om tegenstrijdigheden te spotten (bijv. beleid A zegt jaarlijks, procedure B zegt tweejaarlijks). | Must | MVP | Alle tiers |
| FO-011 | Landscape & Analyse | Delta-scan (versievergelijking in tijd) | Bij een nieuwe scan alleen gewijzigde documenten opnieuw verwerken en aangeven wat is veranderd t.o.v. de vorige scan. | Should | V2 | Pro / Enterprise |
| FO-012 | Normenkader & Triage | Standaard normenkaders selecteren | Keuze uit ingebouwde normenkaders (bijv. ISO 9001, ISO 14001, ISO 27001, NEN, VCA). | Must | MVP | Alle tiers |
| FO-013 | Normenkader & Triage | Eigen/maatwerk normenkader inladen | Mogelijkheid om een eigen checklist of interne norm als CSV/Excel/PDF te importeren en te mappen. | Could | V2 | Enterprise |
| FO-014 | Normenkader & Triage | Automatische triage per norm-eis | Classificeren van elke eis als: Conform / Positief, Minor tekortkoming, Major tekortkoming, of Onduidelijk (interview nodig). | Must | MVP | Alle tiers |
| FO-015 | Normenkader & Triage | Onderbouwing met bronverwijzing | Elke triage-bevinding toont het exacte document, de sectie/pagina en het citaat waarop de AI-conclusie rust. | Must | MVP | Alle tiers |
| FO-016 | Normenkader & Triage | Handmatige override & auditor-notities | Auditor kan de AI-classificatie handmatig aanpassen (bijv. van Minor naar Conform) en een eigen toelichting opslaan. | Must | MVP | Alle tiers |
| FO-017 | Actieplan & Planning | Gap-analyse & actielijst | Overzicht van alle gaten en inconsistenties met voorgestelde vervolgacties en prioriteit. | Must | MVP | Alle tiers |
| FO-018 | Actieplan & Planning | Automatische interviewvragen per rol | Genereren van gerichte audit-/interviewvragen per afdeling of functie (bijv. HR, IT, Directie) voor alle openstaande punten. | Should | MVP | Pro / Enterprise |
| FO-019 | Actieplan & Planning | Afspraak- & auditplanning | Koppelen van interviewonderwerpen aan een auditagenda / tijdsloten met agenda-export (.ics) of kalenderkoppeling. | Could | V2 | Pro / Enterprise |
| FO-020 | Rapportage & Export | Export naar Excel / CSV | Volledig triage-overzicht, bevindingen en actielijst exporteren naar een gestructureerd .xlsx- of .csv-bestand. | Must | MVP | Alle tiers |
| FO-021 | Rapportage & Export | Export naar PDF-rapport | Netjes opgemaakt managementsamenvatting- en audit-trierapport in PDF (met eigen logo voor Pro/Enterprise). | Should | MVP | Alle tiers |
| FO-022 | Platform & BYOK | Bring Your Own Key (BYOK) instellingen | Klant kan een eigen API-key invoeren (OpenAI, Anthropic, Azure OpenAI) met keuze voor model/regio. | Must | MVP | Pro / Enterprise |
| FO-023 | Platform & BYOK | Tokenlimiet & verbruiksdashboard | Inzicht in verbruikte tokens per scan/workspace; voor platform-key geldt een maandelijks limiet per tier. | Must | MVP | Alle tiers |
| FO-024 | Platform & BYOK | Multi-tenant workspaces | Adviseurs/auditors kunnen meerdere gescheiden klantomgevingen aanmaken en beheren vanuit één account. | Must | MVP | Pro / Enterprise |
| FO-025 | Platform & BYOK | Onboarding- / Quickstart-wizard | Stapsgewijze begeleiding voor het koppelen van de eerste bron, normkeuze en eerste scan. | Should | MVP | Alle tiers |
| FO-026 | Platform & BYOK | SSO (SAML / Entra ID) & teamrechten (RBAC) | Centraal inloggen en rollen (Admin, Auditor, Alleen lezen/klant) per workspace. | Could | V2 | Enterprise |
| FO-027 | API & MCP | REST API (API-first) & OpenAPI-spec | Elke kernactie (bronnen koppelen, scan starten, triage opvragen, bevinding aanpassen, export) is volledig programmatisch aan te sturen via een gedocumenteerde REST API (OpenAPI 3.1). | Must | MVP | Alle tiers |
| FO-028 | API & MCP | MCP-server (Model Context Protocol) | Standaard MCP-server zodat AI-clients/agents (bijv. Claude, Cursor, interne agents) read-only of gecontroleerd scans, inconsistenties en triage-bevindingen kunnen opvragen. | Must | MVP | Pro / Enterprise |
| FO-029 | Website & UI | Publieke website & Trust Page | Eenvoudige marketing- en productwebsite (.com) met duidelijke waardepropositie, transparante prijzen, API/MCP-docs link en een /security Trust Page (DPA, EU-hosting, BYOK). | Must | MVP | Alle tiers |
| FO-030 | Website & UI | KISS Dashboard & Triagescherm | Minimalistisch hoofdscherm gericht op de 3 kernvragen: 1) Wat is verbonden? 2) Waar zitten de gaten/inconsistenties? 3) Wat zijn de volgende acties? | Must | MVP | Alle tiers |
| FO-031 | Website & UI | Vergelijkingspagina vs. bestaande tools | Dedicated /compare-pagina die helder en eerlijk vergelijkt t.o.v. Vanta/Drata, Enterprise GRC (bijv. AuditBoard) en handmatig auditwerk op punten als: onbeperkte read-only bronnen, Nextcloud-support, BYOK, inconsistency check en API/MCP. | Must | MVP | Alle tiers |
| FO-032 | Website & UI | SEO-basis & structured data | Unieke title-tags, meta-descriptions, schone URL-structuur, Open Graph-tags, XML-sitemap, robots.txt en Schema.org markup (SoftwareApplication, FAQPage). | Must | MVP | Alle tiers |

## NFO

| ID | Categorie | Requirement | Meetbare Norm / Target | Prioriteit | Tier |
|---|---|---|---|---|---|
| NFO-001 | Beveiliging | Read-only toegangsprincipe (Least Privilege) | Alle cloud-connectoren (Nextcloud, SharePoint, Drive) vragen uitsluitend read-only scopes aan; de tool kan niets wijzigen of verwijderen. | Must | Alle tiers |
| NFO-002 | Beveiliging | Encryptie in transit & at rest | TLS 1.3 voor alle netwerkverkeer; AES-256 voor opgeslagen metadata, tokens en API-keys. | Must | Alle tiers |
| NFO-003 | Beveiliging | Veilige opslag BYOK-sleutels | Klant-API-keys worden versleuteld opgeslagen in een KMS/secret vault (bijv. Cloudflare Secrets / HashiCorp Vault) en nooit gelogd of teruggetoond. | Must | Pro / Enterprise |
| NFO-004 | Beveiliging | Zero Data Retention (ZDR) optie | Brondocumenten worden alleen in-memory / tijdelijk verwerkt tijdens een scan en na indexatie niet permanent bewaard (alleen metadata/resultaten). | Should | Alle tiers |
| NFO-005 | Beveiliging | Volledige Audit Logging | Loggen van wie wanneer welke bron heeft gekoppeld, scan heeft gestart of rapport heeft geëxporteerd (minimaal 12 maanden bewaard). | Should | Enterprise |
| NFO-006 | Privacy & Soevereiniteit | EU Data Residency | Alle platformdata, databases en verwerkingen blijven binnen de EU (bijv. Cloudflare EU-regio / Duitsland of Nederland). | Must | Alle tiers |
| NFO-007 | Privacy & Soevereiniteit | AVG / GDPR-compliance & DPA | Standaard verwerkersovereenkomst (DPA) en transparante /security Trust Page beschikbaar op de website. | Must | Alle tiers |
| NFO-008 | Privacy & Soevereiniteit | Self-hosted / VPC deployment optie | Mogelijkheid om de applicatie als container (Docker) in de eigen cloud/VPC van een Enterprise-klant te draaien. | Could | Enterprise |
| NFO-009 | Performance & Schaal | Asynchrone verwerking (Queue) | Grote documentscans draaien asynchroon in de achtergrond met voortgangsindicator en optionele e-mailnotificatie bij gereedheid. | Must | Alle tiers |
| NFO-010 | Performance & Schaal | Rate-limit afhandeling externe API's | Automatische exponential backoff & retry-logica bij rate limits van Microsoft Graph, Google Drive of Nextcloud. | Must | Alle tiers |
| NFO-011 | Performance & Schaal | Chunking & context-optimalisatie | Grote PDF's/DOCX-bestanden worden slim opgedeeld zodat tokenlimieten van LLM's niet worden overschreden. | Must | Alle tiers |
| NFO-012 | Betrouwbaarheid | Beschikbaarheid (Uptime SLA) | Streefwaarde 99,5% voor Starter/Pro en 99,9% SLA voor Enterprise (gehost via Cloudflare infrastructuur). | Should | Alle tiers |
| NFO-013 | Betrouwbaarheid | Geautomatiseerde back-ups | Dagelijkse versleutelde back-ups van workspace-metadata, normmappings en triage-resultaten (retentie 30 dagen). | Should | Alle tiers |
| NFO-014 | Bruikbaarheid | Meertaligheid (i18n: NL & EN) | Interface en exportrapporten beschikbaar in het Nederlands en Engels, passend bij .com / internationale ambitie. | Should | Alle tiers |
| NFO-015 | Bruikbaarheid | Responsieve webinterface | Volledig bruikbaar op desktop en tablet (handig voor auditors op locatie tijdens interviews). | Should | Alle tiers |
| NFO-016 | Onderhoudbaarheid | Modulaire connector-architectuur | Nieuwe bronnen (bijv. Confluence, Notion, Dropbox) kunnen via één gestandaardiseerde interface worden toegevoegd zonder kernlogica aan te passen. | Must | Alle tiers |
| NFO-017 | Compliance (Intern) | ISO 27001 'dogfooding' | Eigen organisatie werkt ISO 27001-compliant en controleert zichzelf met de eigen tool; formele certificering volgt bij eerste Enterprise-eis. | Could | Intern |
| NFO-018 | Architectuur & API | API-first ontwerpprincipe | Alle businesslogica leeft in de backend-API. De web-UI, CLI en MCP-server zijn dunne clients bovenop exact dezelfde API (geen losse logica in de frontend). | Must | Alle tiers |
| NFO-019 | Bruikbaarheid (UX) | KISS-principe (Keep It Simple) | Zo simpel mogelijk, maar niet simpeler: maximaal 3 klikken naar elke kernactie, rustige typografie, geen onnodige velden of jargon in de interface. | Must | Alle tiers |
| NFO-020 | Beveiliging | API-authenticatie & Scoped Tokens | Beveiligde API- en MCP-toegang via persoonlijke/workspace API-tokens (Bearer) met instelbare scopes (read-only vs. read/write) en directe intrekking. | Must | Alle tiers |
| NFO-021 | Performance & SEO | Core Web Vitals & SSR/SSG | Publieke website wordt statisch of server-side gerenderd (bijv. Astro/Next.js op Cloudflare Pages) met snelle laadtijden (LCP < 2,5s) en Lighthouse SEO/Performance-score ≥ 90. | Must | Alle tiers |
