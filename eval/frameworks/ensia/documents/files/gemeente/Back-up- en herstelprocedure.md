# Back-up- en herstelprocedure

Gemeente Ravenzijl · Team ICT-beheer · Versie 3.0, 2 april 2025 · Vastgesteld door het hoofd Bedrijfsvoering

## 1 Toepassing

Deze procedure geldt voor alle servers, databases en bestandsopslag die het team ICT-beheer beheert in het eigen rekencentrum en in de tweede serverruimte in de gemeentewerf. Systemen die een leverancier als dienst levert, vallen er niet onder; daarvoor gelden de afspraken in het contract met die leverancier. Deze procedure is geen continuïteitsplan: zij beschrijft alleen hoe back-ups worden gemaakt en teruggezet.

## 2 Back-ups maken

Het team ICT-beheer maakt iedere nacht een back-up van alle servers en databases. Een kopie van iedere back-up gaat dezelfde nacht naar de opslag in de gemeentewerf, op ruim drie kilometer afstand van het gemeentehuis. Eenmaal per week wordt daarnaast een kopie gemaakt die na het schrijven niet meer gewijzigd of verwijderd kan worden, ook niet door een beheerder.

De dagelijkse back-ups worden 35 dagen bewaard. De wekelijkse onveranderbare kopieën worden 13 weken bewaard.

De back-upsoftware meldt iedere ochtend per systeem of de back-up gelukt is. De dienstdoende beheerder controleert die melding voor 10.00 uur en start een mislukte back-up opnieuw.

## 3 Bescherming tegen ransomware

De back-upomgeving staat in een apart netwerksegment. Beheerders loggen daar in met een apart account met tweestapsverificatie, dat zij niet voor ander werk gebruiken. De wekelijkse onveranderbare kopie is bedoeld om ook na een aanval met gijzelsoftware een schone versie te hebben.

## 4 Hersteltesten

Iedere zes maanden zet het team ICT-beheer een volledige omgeving terug uit de back-up en legt de uitkomst vast in een testverslag. De test wordt afwisselend gedaan voor het zaaksysteem en voor de omgeving van het sociaal domein. Het testverslag noemt hoe lang het herstel duurde, of alle gegevens terug waren en welke problemen er waren.

De laatste hersteltesten zijn uitgevoerd op 18 maart 2025 en 23 september 2025; beide zijn geslaagd. Bij de test van september duurde het terugzetten van de database van het sociaal domein twee uur langer dan verwacht; de oorzaak was een trage verbinding met de gemeentewerf, die inmiddels is vervangen.

Na een grote wijziging in de back-upomgeving, zoals een nieuwe versie van de back-upsoftware, voert het team binnen een maand een extra hersteltest uit.

## 5 Terugzetten op verzoek

Een medewerker die een bestand kwijt is, vraagt via de servicedesk om herstel. De beheerder zet het bestand terug als de aanvraag van de medewerker zelf of van diens leidinggevende komt. Het terugzetten van een volledige database gebeurt alleen na akkoord van de systeemeigenaar.

## 6 Rollen

- **Team ICT-beheer**: maakt en controleert de back-ups, voert de hersteltesten uit.
- **Hoofd Bedrijfsvoering**: stelt deze procedure vast en ontvangt de testverslagen.
- **Systeemeigenaar**: geeft akkoord op het terugzetten van een volledige database.
- **CISO**: krijgt een kopie van de testverslagen en neemt afwijkingen op in de kwartaalrapportage.

## 7 Herziening

Het team ICT-beheer bekijkt deze procedure ieder jaar in het voorjaar en past haar aan als de omgeving verandert.
