"""Build a real-size synthetic document set for measuring a scan: tokens, time and cost.

    uv run python scripts/build_realsize_set.py                  # write eval/realsize/files/ (git-ignored)
    uv run python scripts/build_realsize_set.py --out DIR --docs 80

The set belongs to Kanaalzicht Demo B.V., a fictional IT service provider made up for this repository;
any resemblance to a real organisation is accidental. Every sentence is put together here from our own
building blocks (no copied text, no text of a standard). Documents are Dutch, like the demo set, and
sized at 2,000 to 8,000 tokens by 2.7 characters per token (`CHARS_PER_TOKEN`). Measured on the
model's tokenizer the text runs at about 2.2 characters per token, so the documents are 2,700 to
9,000 tokens, about 4,900 on average (docs/reference/pricing-cost-model.md).

The output is deterministic for a given seed and document count. Facts are fixed per organisation
(who does what, how often), so documents restate each other the way a real file pile does, with a few
deliberate deviations between versions of a policy and its procedure. There is no gold set: this set
measures cost and duration, not quality (the quality thresholds live in eval/demo).
"""

from __future__ import annotations

import argparse
import random
import shutil
import sys
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "eval" / "realsize" / "files"
CHARS_PER_TOKEN = 2.7  # sizing only; measured 2.18 (cost model)
ORG = "Kanaalzicht Demo B.V."

ROLES = {
    "dir": "de directie",
    "ciso": "de security officer",
    "kam": "de kwaliteitscoördinator",
    "sb": "de systeembeheerder",
    "sd": "de servicedeskmedewerker",
    "tl": "de teamleider operations",
    "hr": "de HR-adviseur",
    "fm": "de facilitair medewerker",
    "inkoop": "de inkoper",
    "dev": "de lead developer",
    "fg": "de privacycoördinator",
    "lg": "de leidinggevende",
    "am": "de accountmanager",
    "eig": "de eigenaar van het systeem",
}
SYSTEMS = [
    "het klantportaal",
    "het ticketsysteem",
    "de hostingomgeving",
    "de back-upomgeving",
    "het HR-systeem",
    "het boekhoudpakket",
    "het monitoringsysteem",
    "de kantoorautomatisering",
    "het wachtwoordkluisje van operations",
    "de beheerwerkplekken",
]
FREQ = [
    "elke maand",
    "ieder kwartaal",
    "twee keer per jaar",
    "jaarlijks",
    "elke week",
    "na iedere grote wijziging",
]


@dataclass(frozen=True)
class Topic:
    key: str
    subject: str  # noun phrase for titles
    actors: tuple[str, ...]
    actions: tuple[tuple[str, str], ...]  # (finite verb, rest of the clause)
    records: tuple[str, ...]
    events: tuple[str, ...]
    facts: tuple[str, ...]


T = [
    Topic(
        "toegang",
        "toegangsbeheer",
        ("sb", "eig", "lg", "sd"),
        (
            ("beoordeelt", "de toegangsrechten van {sys}"),
            ("verwijdert", "accounts die langer dan negentig dagen niet zijn gebruikt"),
            ("vraagt", "nieuwe rechten aan via een wijzigingsverzoek in het ticketsysteem"),
            ("keurt", "verzoeken voor beheerrechten op {sys} goed"),
            ("legt", "per rol vast welke rechten nodig zijn voor {sys}"),
            ("controleert", "of gedeelde accounts nog een benoemde eigenaar hebben"),
            ("trekt", "de rechten van vertrekkende medewerkers in"),
            ("past", "de rechten aan na een functiewijziging"),
            ("vergelijkt", "de lijst met actieve accounts met de personeelslijst van HR"),
            ("meldt", "afwijkingen in de rechten aan de security officer"),
        ),
        ("het autorisatieregister", "het ticketsysteem", "de rechtenmatrix"),
        ("een indiensttreding", "een functiewijziging", "een uitdiensttreding", "een melding van HR"),
        (
            "Beheerrechten worden alleen toegekend op naam; gedeelde beheeraccounts zijn niet toegestaan.",
            "Iedere medewerker krijgt de rechten die nodig zijn voor zijn rol en niet meer.",
            "Toegang op afstand tot de hostingomgeving loopt via een beveiligde verbinding met een tweede factor.",
        ),
    ),
    Topic(
        "wachtwoord",
        "wachtwoorden en authenticatie",
        ("sb", "sd", "ciso"),
        (
            ("stelt", "een tweede factor verplicht voor {sys}"),
            ("reset", "een wachtwoord pas nadat de identiteit van de aanvrager is gecontroleerd"),
            ("bewaart", "servicewachtwoorden in het wachtwoordkluisje van operations"),
            ("wijzigt", "standaardwachtwoorden van nieuwe apparatuur voor ingebruikname"),
            ("controleert", "of wachtwoorden voldoen aan de minimale lengte van veertien tekens"),
            ("blokkeert", "een account na tien mislukte inlogpogingen"),
            ("vervangt", "het wachtwoord van een serviceaccount wanneer een beheerder vertrekt"),
        ),
        ("het wachtwoordkluisje van operations", "het ticketsysteem", "het configuratieoverzicht"),
        ("een verloren telefoon", "een vermoeden van misbruik", "de ingebruikname van een nieuw systeem"),
        (
            "Wachtwoorden worden nooit per e-mail of chat gedeeld.",
            "Een wachtwoord bestaat uit ten minste veertien tekens; een zin van losse woorden mag ook.",
        ),
    ),
    Topic(
        "backup",
        "back-up en herstel",
        ("sb", "tl"),
        (
            ("controleert", "of er een volledige back-up is van {sys}"),
            ("test", "het herstel van een willekeurig gekozen systeem"),
            ("controleert", "de meldingen van de back-upsoftware"),
            ("bewaart", "een kopie van de back-ups op een tweede locatie"),
            ("verwijdert", "back-ups die ouder zijn dan de bewaartermijn"),
            ("registreert", "mislukte back-ups als incident in het ticketsysteem"),
            ("bespreekt", "de uitkomst van de hersteltest in het teamoverleg"),
        ),
        ("het back-uplogboek", "het testverslag herstel", "het ticketsysteem"),
        ("een mislukte back-up", "een verzoek om herstel", "de ingebruikname van een nieuwe server"),
        (
            "Back-ups van klantomgevingen worden 35 dagen bewaard.",
            "De tweede locatie ligt in een ander datacenter in Nederland.",
            "Een hersteltest geldt als geslaagd wanneer het systeem binnen vier uur weer bruikbaar is.",
        ),
    ),
    Topic(
        "incident",
        "incidentbeheer",
        ("sd", "ciso", "tl"),
        (
            ("registreert", "ieder beveiligingsincident in het ticketsysteem"),
            ("beoordeelt", "de ernst van een incident aan de hand van de impacttabel"),
            ("informeert", "de klant binnen vier uur over een incident met hoge impact"),
            ("schakelt", "de security officer in bij een vermoedelijk datalek"),
            ("sluit", "een incident pas af nadat de oorzaak is vastgesteld"),
            ("evalueert", "grote incidenten binnen twee weken met de betrokkenen"),
            ("rapporteert", "het aantal incidenten aan de directie"),
            ("bewaart", "bewijsmateriaal van een incident ongewijzigd"),
        ),
        ("het incidentregister", "het ticketsysteem", "het evaluatieverslag"),
        ("een melding van een klant", "een alarm uit het monitoringsysteem", "een phishingmelding"),
        (
            "Iedere medewerker meldt een vermoedelijk incident direct bij de servicedesk.",
            "Een datalek wordt binnen 72 uur na ontdekking beoordeeld op meldplicht.",
        ),
    ),
    Topic(
        "leverancier",
        "leveranciersbeheer",
        ("inkoop", "ciso", "kam", "am"),
        (
            ("beoordeelt", "nieuwe leveranciers op beveiliging en kwaliteit"),
            ("sluit", "een verwerkersovereenkomst af met iedere leverancier die persoonsgegevens verwerkt"),
            ("evalueert", "de belangrijkste leveranciers"),
            ("houdt", "het leveranciersoverzicht actueel"),
            ("vraagt", "een recente verklaring of een certificaat op bij kritische leveranciers"),
            ("bespreekt", "tekortkomingen van een leverancier in het leveranciersoverleg"),
        ),
        ("het leveranciersoverzicht", "het contractenregister", "het verslag van het leveranciersoverleg"),
        ("een nieuwe leverancier", "een verlenging van een contract", "een klacht over een leverancier"),
        (
            "Kritische leveranciers zijn leveranciers zonder wie de dienstverlening aan klanten stopt.",
            "Een leverancier krijgt alleen toegang tot systemen via een account op naam.",
        ),
    ),
    Topic(
        "wijziging",
        "wijzigingsbeheer",
        ("tl", "sb", "dev"),
        (
            ("dient", "een wijzigingsverzoek in voor iedere aanpassing aan {sys}"),
            ("beoordeelt", "het risico van een wijziging voordat deze wordt gepland"),
            ("plant", "standaardwijzigingen buiten kantoortijd"),
            ("test", "een wijziging eerst in de testomgeving"),
            ("beschrijft", "per wijziging hoe deze kan worden teruggedraaid"),
            ("keurt", "wijzigingen met hoge impact goed in het wijzigingsoverleg"),
            ("informeert", "klanten vooraf over wijzigingen die hun dienst raken"),
        ),
        ("het wijzigingsregister", "het ticketsysteem", "het verslag van het wijzigingsoverleg"),
        ("een noodwijziging", "een verzoek van een klant", "een nieuwe softwareversie"),
        (
            "Een noodwijziging wordt achteraf binnen twee werkdagen alsnog beoordeeld.",
            "Het wijzigingsoverleg komt iedere dinsdag bijeen.",
        ),
    ),
    Topic(
        "asset",
        "bedrijfsmiddelen",
        ("sb", "fm", "lg"),
        (
            ("registreert", "iedere laptop en telefoon in het configuratieoverzicht"),
            ("koppelt", "ieder bedrijfsmiddel aan een eigenaar"),
            ("wist", "gegevensdragers voordat apparatuur het bedrijf verlaat"),
            ("controleert", "of uitgegeven apparatuur bij vertrek is ingeleverd"),
            ("actualiseert", "het configuratieoverzicht"),
            ("versleutelt", "de opslag van iedere laptop"),
        ),
        ("het configuratieoverzicht", "het uitgifteformulier", "het vernietigingscertificaat"),
        ("een uitdiensttreding", "de aanschaf van nieuwe apparatuur", "verlies of diefstal"),
        (
            "Afgeschreven gegevensdragers worden vernietigd door een gecertificeerd bedrijf.",
            "Privéapparatuur mag alleen bij de kantoorautomatisering via de beveiligde app.",
        ),
    ),
    Topic(
        "personeel",
        "personeel en screening",
        ("hr", "lg", "dir"),
        (
            ("vraagt", "een verklaring omtrent het gedrag aan voor nieuwe medewerkers met beheerrechten"),
            ("laat", "iedere nieuwe medewerker de geheimhoudingsverklaring tekenen"),
            ("meldt", "een uitdiensttreding uiterlijk vijf werkdagen vooraf aan de servicedesk"),
            ("voert", "een exitgesprek met iedere vertrekkende medewerker"),
            ("bespreekt", "de ontwikkeling van iedere medewerker in het jaargesprek"),
            ("controleert", "of de inwerkchecklist volledig is afgerond"),
        ),
        ("het personeelsdossier", "de inwerkchecklist", "het HR-systeem"),
        ("een indiensttreding", "een uitdiensttreding", "een functiewijziging"),
        (
            "Inhuurkrachten tekenen dezelfde geheimhoudingsverklaring als medewerkers.",
            "De proeftijd wordt na een maand en na twee maanden besproken.",
        ),
    ),
    Topic(
        "bewustwording",
        "bewustwording en opleiding",
        ("ciso", "hr", "lg"),
        (
            ("organiseert", "een korte training over phishing en veilig werken"),
            ("stuurt", "een oefenmail om het meldgedrag te toetsen"),
            ("houdt", "per medewerker bij welke trainingen zijn gevolgd"),
            ("bespreekt", "de uitkomst van de phishingoefening in het werkoverleg"),
            ("plant", "voor nieuwe medewerkers de introductietraining in de eerste maand"),
            ("stelt", "het opleidingsplan op"),
        ),
        ("de opleidingsmatrix", "het opleidingsplan", "het HR-systeem"),
        ("een nieuwe dreiging", "een indiensttreding", "een incident door menselijk handelen"),
        (
            "Beheerders volgen naast de algemene training een verdiepingsmodule.",
            "Wie de training niet binnen drie maanden volgt, krijgt een herinnering via de leidinggevende.",
        ),
    ),
    Topic(
        "fysiek",
        "fysieke beveiliging",
        ("fm", "sb"),
        (
            ("geeft", "toegangspassen alleen uit na een verzoek van de leidinggevende"),
            ("controleert", "de toegangslog van de serverruimte"),
            ("begeleidt", "bezoekers in de kantoorruimte"),
            ("test", "het alarmsysteem en de noodstroomvoorziening"),
            ("blokkeert", "passen die zijn verloren of niet zijn ingeleverd"),
        ),
        ("het bezoekersregister", "de toegangslog", "het onderhoudsrapport"),
        ("een verloren pas", "een bezoek van een leverancier", "een alarmmelding"),
        (
            "Bezoekers dragen zichtbaar een bezoekerspas.",
            "De serverruimte is alleen toegankelijk voor systeembeheerders en de facilitair medewerker.",
        ),
    ),
    Topic(
        "continuiteit",
        "continuïteit",
        ("dir", "tl", "ciso"),
        (
            ("actualiseert", "het continuïteitsplan"),
            ("oefent", "de uitwijk naar het tweede datacenter"),
            ("bepaalt", "per dienst de maximale hersteltijd"),
            ("bespreekt", "de uitkomst van de oefening met de directie"),
            ("houdt", "een lijst bij met contactgegevens voor een calamiteit"),
        ),
        ("het continuïteitsplan", "het oefenverslag", "de calamiteitenkaart"),
        ("een stroomstoring", "uitval van het datacenter", "een ransomware-aanval"),
        ("De crisisorganisatie bestaat uit de directie, de teamleider operations en de security officer.",),
    ),
    Topic(
        "privacy",
        "privacy",
        ("fg", "hr", "am"),
        (
            ("houdt", "het verwerkingsregister bij"),
            ("beoordeelt", "nieuwe verwerkingen van persoonsgegevens vooraf"),
            ("behandelt", "verzoeken van betrokkenen binnen een maand"),
            ("controleert", "of bewaartermijnen worden nageleefd"),
            ("adviseert", "over een gegevensbeschermingseffectbeoordeling"),
        ),
        ("het verwerkingsregister", "het register van datalekken", "het privacydossier"),
        ("een verzoek om inzage", "een nieuwe verwerking", "een vermoedelijk datalek"),
        ("Persoonsgegevens van sollicitanten worden vier weken na de procedure verwijderd.",),
    ),
    Topic(
        "klacht",
        "klachten",
        ("am", "kam", "sd"),
        (
            ("registreert", "iedere klacht in het klachtenregister"),
            ("bevestigt", "de ontvangst van een klacht binnen één werkdag"),
            ("stuurt", "binnen tien werkdagen een inhoudelijke reactie"),
            ("analyseert", "de oorzaak van terugkerende klachten"),
            ("rapporteert", "de klachten aan de directie"),
            ("controleert", "of een corrigerende maatregel heeft gewerkt"),
        ),
        ("het klachtenregister", "het kwartaaloverzicht klachten", "het ticketsysteem"),
        ("een klacht per e-mail", "een klacht via de accountmanager", "een terugkerende klacht"),
        ("Een klacht is iedere uiting van ontevredenheid van een klant over onze dienstverlening.",),
    ),
    Topic(
        "tevredenheid",
        "klanttevredenheid",
        ("am", "kam"),
        (
            ("voert", "een tevredenheidsonderzoek uit onder alle klanten"),
            ("bespreekt", "de dienstverlening met iedere klant in het serviceoverleg"),
            ("verzamelt", "na het sluiten van een ticket een korte beoordeling"),
            ("analyseert", "de scores per dienst"),
            ("legt", "verbeterpunten vast in het verbeterregister"),
        ),
        ("het verbeterregister", "het rapport klanttevredenheid", "het verslag van het serviceoverleg"),
        ("een lage score", "het einde van een contractjaar", "een nieuwe dienst"),
        ("Het doel is een gemiddelde klantbeoordeling van ten minste 7,8.",),
    ),
    Topic(
        "audit",
        "interne audits",
        ("kam", "ciso"),
        (
            ("stelt", "het auditprogramma voor het komende jaar op"),
            ("voert", "interne audits uit op de processen van het managementsysteem"),
            ("rapporteert", "de bevindingen aan de proceseigenaar"),
            ("volgt", "de afhandeling van bevindingen op"),
            ("kiest", "auditoren die het eigen werk niet beoordelen"),
        ),
        ("het auditprogramma", "het auditrapport", "het verbeterregister"),
        ("een bevinding", "een wijziging in een proces", "een klacht van een klant"),
        ("Ieder proces wordt ten minste eens in de drie jaar intern geaudit.",),
    ),
    Topic(
        "directie",
        "directiebeoordeling",
        ("dir", "kam"),
        (
            ("beoordeelt", "het managementsysteem"),
            ("bespreekt", "de uitkomsten van audits, klachten en incidenten"),
            ("stelt", "de doelstellingen voor het komende jaar vast"),
            ("besluit", "over middelen voor verbeteringen"),
            ("legt", "de besluiten vast in het verslag van de directiebeoordeling"),
        ),
        ("het verslag van de directiebeoordeling", "het actieoverzicht", "het jaarplan"),
        ("het einde van het jaar", "een grote wijziging in de organisatie", "een nieuwe klantgroep"),
        ("De directiebeoordeling vindt plaats in januari.",),
    ),
    Topic(
        "document",
        "documentbeheer",
        ("kam", "lg"),
        (
            ("geeft", "ieder beleidsdocument een versienummer en een eigenaar"),
            ("laat", "nieuwe versies goedkeuren door de directie"),
            ("archiveert", "vervallen versies in de archiefmap"),
            ("controleert", "of documenten binnen de reviewtermijn zijn herzien"),
            ("publiceert", "geldende documenten op het intranet"),
        ),
        ("het documentoverzicht", "de archiefmap", "het intranet"),
        ("een nieuwe versie", "een verlopen reviewdatum", "een wijziging in een proces"),
        ("Alleen de versie op het intranet is geldig; afdrukken zijn ongecontroleerde kopieën.",),
    ),
    Topic(
        "risico",
        "risicobeheer",
        ("ciso", "dir", "kam"),
        (
            ("actualiseert", "het risicoregister"),
            ("beoordeelt", "risico's op kans en impact"),
            ("kiest", "per risico een maatregel en een eigenaar"),
            ("bespreekt", "risico's boven de acceptatiegrens met de directie"),
            ("controleert", "of maatregelen uit het risicoregister zijn uitgevoerd"),
        ),
        ("het risicoregister", "het verslag van de risicosessie", "het jaarplan"),
        ("een nieuwe dienst", "een groot incident", "een nieuwe leverancier"),
        ("Een risico met een score van 12 of hoger vraagt een besluit van de directie.",),
    ),
    Topic(
        "kwetsbaarheid",
        "patches en kwetsbaarheden",
        ("sb", "ciso"),
        (
            ("installeert", "beveiligingsupdates op {sys}"),
            ("scant", "de externe systemen op bekende kwetsbaarheden"),
            ("beoordeelt", "nieuwe kwetsbaarheidsmeldingen van leveranciers"),
            ("registreert", "uitgestelde updates met een reden in het ticketsysteem"),
            ("laat", "een penetratietest uitvoeren op het klantportaal"),
        ),
        ("het patchoverzicht", "het scanrapport", "het ticketsysteem"),
        ("een kritieke kwetsbaarheid", "een nieuwe softwareversie", "de uitkomst van een scan"),
        ("Kritieke updates worden binnen veertien dagen geïnstalleerd.",),
    ),
    Topic(
        "dienst",
        "dienstverlening en servicelevels",
        ("tl", "am", "sd"),
        (
            ("bewaakt", "de afgesproken reactietijden per klant"),
            ("rapporteert", "de behaalde servicelevels aan de klant"),
            ("bespreekt", "overschrijdingen van servicelevels in het teamoverleg"),
            ("legt", "afspraken met klanten vast in de dienstbeschrijving"),
            ("plant", "onderhoud in overleg met de klant"),
        ),
        ("de servicerapportage", "de dienstbeschrijving", "het ticketsysteem"),
        ("een storing", "een nieuwe klant", "een overschreden reactietijd"),
        ("Een storing met prioriteit 1 wordt binnen een half uur opgepakt.",),
    ),
]

GENERIC = [
    "Afwijken van deze afspraken mag alleen na schriftelijke toestemming van {r}.",
    "Vragen over dit onderwerp gaan naar {r}.",
    "Waar dit document een termijn noemt, gaat het om werkdagen tenzij anders vermeld.",
    "{R} zorgt dat de betrokken medewerkers deze afspraken kennen.",
    "De uitvoering wordt meegenomen in de interne audit.",
    "Verbeterpunten komen in het verbeterregister met een eigenaar en een datum.",
    "Bij twijfel kiest de medewerker voor de voorzichtige weg en vraagt hij advies aan {r}.",
    "Deze afspraken gelden voor medewerkers, inhuurkrachten en stagiairs.",
    "Wie merkt dat de praktijk afwijkt van dit document, meldt dat aan {r}.",
    "Het document wordt herzien wanneer de werkwijze verandert, en anders {f}.",
]

KINDS = {
    "beleid": ("Beleid", (2_000, 4_500)),
    "procedure": ("Procedure", (2_500, 6_000)),
    "werkinstructie": ("Werkinstructie", (2_000, 3_500)),
    "register": ("Register", (2_000, 5_000)),
    "verslag": ("Verslag", (2_500, 5_500)),
    "plan": ("Plan", (3_500, 8_000)),
    "handboek": ("Handboek", (6_000, 8_000)),
}


def _fill(text: str, rng: random.Random) -> str:
    return (
        text.replace("{sys}", rng.choice(SYSTEMS))
        .replace("{r}", ROLES[rng.choice(list(ROLES))])
        .replace("{R}", _cap(ROLES[rng.choice(list(ROLES))]))
        .replace("{f}", rng.choice(FREQ))
    )


def _cap(s: str) -> str:
    return s[:1].upper() + s[1:]


class Org:
    """Facts fixed for the whole organisation: who performs an action and how often."""

    def __init__(self, seed: int) -> None:
        rng = random.Random(seed)  # noqa: S311 - reproducible test data, not security
        self.who: dict[tuple[str, int], str] = {}
        self.freq: dict[tuple[str, int], str] = {}
        for t in T:
            for i in range(len(t.actions)):
                self.who[(t.key, i)] = rng.choice(t.actors)
                self.freq[(t.key, i)] = rng.choice(FREQ)


def sentences(t: Topic, org: Org, rng: random.Random, deviate: bool) -> list[str]:
    """Every sentence the topic can give in one document, in a random order."""
    out: list[str] = []
    for i, (verb, rest) in enumerate(t.actions):
        actor = ROLES[org.who[(t.key, i)]]
        freq = org.freq[(t.key, i)]
        if deviate and i == 0:  # a second version or a procedure that drifted from its policy
            freq = FREQ[(FREQ.index(freq) + 2) % len(FREQ)]
        rest_f = _fill(rest, rng)
        rec = rng.choice(t.records)
        ev = rng.choice(t.events)
        out += [
            f"{_cap(actor)} {verb} {rest_f} {freq}.",
            f"Bij {ev} {verb} {actor} {rest_f}.",
            f"{_cap(freq)} {verb} {actor} {rest_f}; de uitkomst staat in {rec}.",
            f"Na {ev} {verb} {actor} zo snel mogelijk {rest_f}, en legt dit vast in {rec}.",
        ]
    out += list(t.facts)
    rng.shuffle(out)
    return out


def register_rows(t: Topic, rng: random.Random, n: int) -> list[str]:
    status = ["afgehandeld", "in behandeling", "gepland", "open", "vervallen"]
    rows = ["Nr.\tDatum\tOnderwerp\tEigenaar\tStatus\tToelichting"]
    for i in range(1, n + 1):
        _verb, rest = rng.choice(t.actions)
        day, month = rng.randint(1, 28), rng.randint(1, 12)
        rows.append(
            f"{t.key[:3].upper()}-2025-{i:03d}\t{day:02d}-{month:02d}-2025\t{_cap(_fill(rest, rng))}\t"
            f"{_cap(ROLES[rng.choice(t.actors)])}\t{rng.choice(status)}\t"
            f"Bij {rng.choice(t.events)}; vastgelegd in {rng.choice(t.records)}."
        )
    return rows


def document(n: int, t: Topic, kind: str, org: Org, rng: random.Random) -> tuple[str, str]:
    label, (lo, hi) = KINDS[kind]
    target_chars = int(rng.uniform(lo, hi) * CHARS_PER_TOKEN)
    version = f"{rng.randint(1, 4)}.{rng.randint(0, 3)}"
    deviate = rng.random() < 0.15
    related = rng.sample([x for x in T if x.key != t.key], 2)
    title = f"{label} {t.subject}"
    lines = [
        f"# {title}",
        "",
        f"{ORG} Versie {version}. Eigenaar: {ROLES[t.actors[0]]}. Vastgesteld door de directie op "
        f"{rng.randint(1, 28)} {rng.choice(['januari', 'maart', 'mei', 'september', 'november'])} 2025.",
        "",
        "## 1 Doel en reikwijdte",
        "",
        f"Dit document beschrijft hoe {ORG} omgaat met {t.subject}. Het geldt voor alle vestigingen en "
        f"voor de diensten die wij aan klanten leveren, zoals hosting, werkplekbeheer en applicatiebeheer.",
        "",
    ]
    size = sum(len(x) + 1 for x in lines)
    pool = sentences(t, org, rng, deviate)
    side = [s for r in related for s in sentences(r, org, rng, False)[:6]]
    section = 2
    if kind == "register":
        lines += ["## 2 Overzicht", ""]
        rows = register_rows(t, rng, max(10, target_chars // 260))
        lines += [*rows, ""]
        size += sum(len(r) + 1 for r in rows)
        section = 3
    headings = [
        "Verantwoordelijkheden",
        "Werkwijze",
        "Vastleggen",
        "Uitzonderingen",
        "Samenhang met andere processen",
        "Controle en verbetering",
        "Toelichting voor medewerkers",
        "Rapportage",
        "Overgangsafspraken",
        "Begrippen",
    ]
    if kind == "verslag":
        headings = [f"Agendapunt {i}" for i in range(1, 15)]
    h = 0
    while size < target_chars:
        if not pool and not side:
            pool = sentences(t, org, rng, deviate)  # long documents restate, as real ones do
        heading = headings[h % len(headings)] + ("" if h < len(headings) else f" (vervolg {h // len(headings)})")
        lines += [f"## {section} {heading}", ""]
        size += len(lines[-2]) + 1
        section, h = section + 1, h + 1
        for _ in range(rng.randint(2, 4)):
            para: list[str] = []
            for _ in range(rng.randint(3, 6)):
                src = side if side and rng.random() < 0.2 else pool
                if not src:
                    src = pool or side
                para.append(src.pop() if src else _fill(rng.choice(GENERIC), rng))
            if rng.random() < 0.4:
                para.append(_fill(rng.choice(GENERIC), rng))
            text = " ".join(para)
            lines += [text, ""]
            size += len(text) + 2
            if size >= target_chars:
                break
    name = f"{n:03d} {title} v{version}.{'txt' if kind == 'register' else 'md'}"
    return name, "\n".join(lines).rstrip() + "\n"


PLAN = [  # (topic key, kinds): which documents the organisation has; cycled to the requested count
    ("toegang", ("beleid", "procedure", "werkinstructie", "register")),
    ("wachtwoord", ("beleid", "werkinstructie")),
    ("backup", ("procedure", "register", "verslag")),
    ("incident", ("procedure", "register", "verslag", "werkinstructie")),
    ("leverancier", ("beleid", "register", "verslag")),
    ("wijziging", ("procedure", "register", "verslag")),
    ("asset", ("procedure", "register")),
    ("personeel", ("handboek", "procedure", "werkinstructie")),
    ("bewustwording", ("plan", "register")),
    ("fysiek", ("beleid", "werkinstructie")),
    ("continuiteit", ("plan", "verslag")),
    ("privacy", ("beleid", "register", "procedure")),
    ("klacht", ("procedure", "register")),
    ("tevredenheid", ("verslag", "plan")),
    ("audit", ("plan", "verslag", "verslag")),
    ("directie", ("verslag", "plan")),
    ("document", ("procedure", "register")),
    ("risico", ("beleid", "register", "verslag")),
    ("kwetsbaarheid", ("procedure", "register")),
    ("dienst", ("handboek", "verslag", "procedure")),
]


def build(out: Path, docs: int = 80, seed: int = 20261224) -> list[Path]:
    org = Org(seed)
    by_key = {t.key: t for t in T}
    pairs = [(k, kind) for k, kinds in PLAN for kind in kinds]
    if out.exists():
        shutil.rmtree(out)
    written = []
    for n in range(1, docs + 1):
        key, kind = pairs[(n - 1) % len(pairs)]
        rng = random.Random(seed * 1_000 + n)  # noqa: S311 - reproducible test data, not security
        name, text = document(n, by_key[key], kind, org, rng)
        folder = out / ("teams" if n % 3 else "intranet")
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / name
        path.write_text(text, encoding="utf-8")
        written.append(path)
    return written


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", type=Path, default=OUT)
    ap.add_argument("--docs", type=int, default=80)
    ap.add_argument("--seed", type=int, default=20261224)
    args = ap.parse_args(argv)
    paths = build(args.out, args.docs, args.seed)
    chars = [p.stat().st_size for p in paths]
    print(
        f"realsize: {len(paths)} documents in {args.out}, {sum(chars):,} bytes, "
        f"about {sum(chars) / CHARS_PER_TOKEN:,.0f} tokens ({min(chars) / CHARS_PER_TOKEN:,.0f} to "
        f"{max(chars) / CHARS_PER_TOKEN:,.0f} per document)"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
