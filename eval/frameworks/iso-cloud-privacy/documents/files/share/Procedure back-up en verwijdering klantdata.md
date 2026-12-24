# Procedure back-up en verwijdering klantdata

Wolkenveld Diensten B.V. (fictieve organisatie)
Versie 2.0, 15 januari 2026. Eigenaar: hoofd Operations. Goedgekeurd door de CISO.

## 1 Doel

Deze procedure beschrijft hoe Operations back-ups maakt van Wolkenveld HR, hoe gegevens worden teruggezet en hoe klantdata wordt verwijderd wanneer een klant vertrekt.

## 2 Back-ups

Van alle databases en de bestandsopslag van Wolkenveld HR wordt elke nacht om 02:00 uur een volledige back-up gemaakt.
Daarnaast worden de transactielogs van de databases elke vijftien minuten veiliggesteld, zodat bij een storing hooguit vijftien minuten aan gegevens verloren gaat.
Back-ups worden 35 dagen bewaard en daarna automatisch verwijderd.
De back-up wordt eerst opgeslagen in het datacenter in Amsterdam en daarna gekopieerd naar de externe opslag in Frankfurt.
Het back-upsysteem stuurt na elke run een rapport naar Operations; een mislukte back-up geeft een melding aan de dienstdoende engineer.

## 3 Informatie voor klanten

Klanten vinden in het klantportaal een beschrijving van wat de back-up omvat, hoe vaak deze wordt gemaakt en hoe lang de kopieën worden bewaard.
De back-up is bedoeld voor herstel van de hele dienst na een storing; klanten kunnen zelf een export maken als zij een eigen kopie willen bewaren.

## 4 Hersteltest

Operations voert elk kwartaal een hersteltest uit, waarbij een volledige back-up wordt teruggezet in een afgeschermde testomgeving.
De uitkomst van iedere hersteltest wordt vastgelegd in het testverslag, met de duur van het herstel en eventuele afwijkingen.
De laatste hersteltest op 7 oktober 2026 was geslaagd; het herstel duurde 2 uur en 10 minuten.

## 5 Herstel op verzoek van een klant

Een klant kan via de servicedesk vragen om gegevens van een bepaald moment terug te zetten, bijvoorbeeld na een fout bij een import.
Herstel op verzoek van een klant wordt uitgevoerd door de dienstdoende engineer, na akkoord van de beheerder van de klant.
Er wordt geen vastlegging gemaakt van herstelacties op verzoek van klanten, omdat dit volgens Operations weinig voorkomt.

## 6 Verwijdering bij vertrek van een klant

Bij het einde van de overeenkomst blokkeert Operations de toegang van de klant tot Wolkenveld HR op de einddatum.
Operations verwijdert de klantdata binnen 90 dagen na het einde van de overeenkomst uit de productieomgeving.
Daarna verdwijnen de gegevens vanzelf uit de back-ups, zodra de laatste back-up met deze gegevens is verlopen.
De hoofd Operations stuurt de klant een bevestiging zodra de klantdata uit de productieomgeving is verwijderd.

## 7 Verwijdering op verzoek tijdens de overeenkomst

Verwijdert een klant zelf gegevens in de applicatie, dan zijn die direct uit de productieomgeving verdwenen en na het verlopen van de back-ups ook daaruit.

## 8 Herziening

Deze procedure wordt elk jaar herzien door de hoofd Operations en na elke mislukte hersteltest.
