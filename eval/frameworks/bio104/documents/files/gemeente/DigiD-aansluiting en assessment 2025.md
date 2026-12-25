# DigiD-aansluiting en beveiligingsassessment 2025

Gemeente Ravenzijl · Eigenaar: afdelingshoofd Publiekszaken · Opgesteld door: CISO en functioneel beheer · 8 oktober 2025

## 1 De aansluiting

De gemeente heeft één DigiD-aansluiting: het inwonersportaal Mijn Ravenzijl. Inwoners loggen daar met DigiD in om een uittreksel aan te vragen, een verhuizing door te geven, een parkeervergunning aan te vragen en de stand van hun aanvragen te volgen. Per maand loggen gemiddeld ruim 6.000 inwoners in.

Het portaal is een standaardproduct van een softwareleverancier. Fictief Webhosting B.V. host het portaal en beheert de webservers, de databaseservers en het netwerk daaromheen. De gemeente doet zelf het functioneel beheer: de inrichting van de formulieren, de koppeling met het zaaksysteem en het beheer van de accounts van medewerkers die aanvragen afhandelen.

## 2 Verdeling van verantwoordelijkheden

Een deel van de eisen voor de DigiD-aansluiting ligt bij de gemeente, een deel bij de hostingpartij en een deel bij beide. De verdeling staat in een bijlage bij de overeenkomst.

In de overeenkomst met Fictief Webhosting B.V. zijn de beveiligingseisen voor de DigiD-aansluiting opgenomen; de gemeentesecretaris heeft de overeenkomst op 3 juni 2024 ondertekend. De hostingpartij levert ieder jaar voor 1 november een eigen verklaring van een IT-auditor aan over het deel van de eisen dat bij haar ligt.

Het informatiebeveiligingsbeleid van de gemeente bevat nog geen afzonderlijke paragraaf over webapplicaties zoals de DigiD-aansluiting. De CISO neemt zo'n paragraaf op bij de volgende herziening van het beleid.

## 3 Beheer van het portaal

Alleen de twee functioneel beheerders van Publiekszaken en hun vervanger kunnen de inrichting van het portaal wijzigen. Zij hebben een persoonlijk beheeraccount met een fysieke beveiligingssleutel. Medewerkers die aanvragen afhandelen, hebben een account zonder beheerrechten.

Wijzigingen in de inrichting worden eerst in een testomgeving uitgeprobeerd. Een tweede beheerder controleert de wijziging voordat die in productie gaat.

## 4 Penetratietesten

Een onafhankelijk securitybedrijf voert ieder jaar een penetratietest uit op de webapplicatie en de onderliggende infrastructuur. De test volgt een vast testplan dat de CISO en de hostingpartij samen opstellen. De laatste test was op 14 mei 2025; de twee bevindingen met een gemiddeld risico zijn opgelost en op 30 juni 2025 met een hertest gecontroleerd. Er waren geen bevindingen met een hoog risico.

Daarnaast laat de gemeente na iedere nieuwe versie van het portaal een beperkte test uitvoeren op de onderdelen die zijn gewijzigd.

## 5 Patches

De hostingpartij installeert kritieke beveiligingspatches binnen veertien dagen en overige patches binnen de maandelijkse onderhoudsronde. Iedere maand stuurt de hostingpartij een overzicht van de geïnstalleerde patches aan het functioneel beheer. Het functioneel beheer legt het overzicht ter informatie voor aan de CISO.

## 6 Het assessment over 2025

Voor de ENSIA-verantwoording over 2025 laat de gemeente een IT-auditor onderzoeken of de maatregelen voor de DigiD-aansluiting per 31 december 2025 zijn opgezet en bestaan. De IT-auditor gebruikt daarbij de verklaring van de hostingpartij voor het deel dat bij haar ligt. Het rapport van de IT-auditor wordt samen met de collegeverklaring voor 1 mei 2026 aangeleverd.

Voorbereiding:

| Stap | Wie | Wanneer |
|---|---|---|
| Bewijsstukken verzamelen | functioneel beheer | november 2025 |
| Verklaring hostingpartij ontvangen | CISO | uiterlijk 1 november 2025 |
| Veldwerk IT-auditor | IT-auditor | januari 2026 |
| Rapport en collegeverklaring | CISO, college | april 2026 |

## 7 Contact

Vragen over de aansluiting gaan naar het functioneel beheer van Publiekszaken. Beveiligingsvragen gaan naar de CISO.
