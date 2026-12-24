# Informatiebeveiligingsbeleid cloud

Wolkenveld Diensten B.V. (fictieve organisatie)
Versie 2.1. Vastgesteld door de directie op 9 september 2026.
Eigenaar: Chief Information Security Officer (CISO).

## 1 Doel en reikwijdte

Wolkenveld levert Wolkenveld HR: een online dienst waarin kleine en middelgrote werkgevers personeelsdossiers, contracten en verlof van hun medewerkers bijhouden.
Dit beleid geldt voor de dienst Wolkenveld HR, voor alle klantdata die daarin is opgeslagen en voor alle medewerkers en ingehuurde krachten van Wolkenveld.
De dienst draait voor alle klanten op dezelfde gedeelde omgeving; dat vraagt om extra zorg voor de scheiding tussen klanten en voor heldere afspraken over wie wat doet.

Klantdata is alle informatie die een klant of zijn gebruikers in Wolkenveld HR invoeren of uploaden, waaronder persoonsgegevens van hun medewerkers.
Voor klantdata is Wolkenveld verwerker; de klant is verwerkingsverantwoordelijke.

## 2 Uitgangspunten

- Wolkenveld behandelt klantdata als vertrouwelijk en gebruikt deze alleen om de dienst te leveren.
- Beveiliging is een gedeelde verantwoordelijkheid van Wolkenveld en de klant; de verdeling staat in de Matrix gedeelde verantwoordelijkheden.
- Maatregelen volgen uit de risicoanalyse, die de CISO elk jaar bijwerkt.
- Medewerkers krijgen alleen toegang tot klantdata als hun taak dat vereist.

## 3 Rollen

De directie stelt dit beleid vast en draagt de eindverantwoordelijkheid voor informatiebeveiliging.
De CISO onderhoudt het beleid, rapporteert elk kwartaal aan de directie en is aanspreekpunt voor klanten over beveiliging.
De functionaris gegevensbescherming (FG) ziet toe op de omgang met persoonsgegevens en is aanspreekpunt voor privacyvragen.
Het team Operations beheert de productieomgeving, de back-ups en de monitoring.

## 4 Scheiding tussen klanten

Iedere klant heeft een eigen database-schema en een eigen versleutelingssleutel; de applicatie controleert bij elk verzoek of de gebruiker bij de juiste klant hoort.
Een gebruiker van de ene klant kan op geen enkele manier gegevens van een andere klant opvragen.
Een extern bureau voert elk jaar een penetratietest uit waarin de scheiding tussen klanten expliciet wordt getest; de laatste test in mei 2026 vond geen doorbraak.
Bevindingen uit de penetratietest worden binnen dertig dagen opgelost of als risico geaccepteerd door de CISO.

## 5 Versleuteling

Al het verkeer tussen gebruikers en Wolkenveld HR loopt via TLS 1.2 of hoger; onversleutelde verbindingen worden geweigerd.
Klantdata in de productiedatabases en in de bestandsopslag is versleuteld met AES-256.
De externe kopie van de back-ups wordt nog niet versleuteld; dit wordt in het tweede kwartaal van 2027 ingevoerd.
Klanten krijgen op hun verzoek een beschrijving van de versleuteling die Wolkenveld toepast.

## 6 Toegang van medewerkers

Medewerkers van Operations werken met een persoonlijk beheeraccount en tweestapsverificatie.
Toegang tot de productieomgeving wordt elk kwartaal herbeoordeeld door de CISO.
Wie uit dienst gaat, verliest op de laatste werkdag alle toegang.

## 7 Leveranciers

Wolkenveld bouwt de dienst op diensten van een beperkt aantal leveranciers.
Leveranciers die klantdata verwerken staan op de Lijst sub-verwerkers en tekenen een overeenkomst met dezelfde verplichtingen als Wolkenveld tegenover de klant heeft.

## 8 Incidenten

Beveiligingsincidenten en datalekken worden behandeld volgens de Procedure datalekken.
Iedere medewerker meldt een vermoed incident direct bij de CISO.

## 9 Bekendmaking en herziening

Dit beleid is bekendgemaakt aan alle medewerkers en staat op het intranet.
De directie herziet het beleid elk jaar, of eerder bij een grote wijziging van de dienst.
