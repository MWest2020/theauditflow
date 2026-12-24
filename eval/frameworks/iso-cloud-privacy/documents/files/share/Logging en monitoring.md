# Logging en monitoring

Wolkenveld Diensten B.V. (fictieve organisatie)
Versie 1.3, 30 juni 2026. Eigenaar: hoofd Operations. Goedgekeurd door de CISO.

## 1 Doel

Dit document beschrijft welke gebeurtenissen in Wolkenveld HR worden vastgelegd, hoe lang die logregels worden bewaard, wie ze bekijkt, en hoe Operations de capaciteit en beschikbaarheid van de dienst bewaakt.

## 2 Welke gebeurtenissen worden gelogd

De applicatie logt inlogpogingen, geslaagd en mislukt, wijzigingen van rechten, het aanmaken en verwijderen van gebruikers, exports van gegevens en alle handelingen van beheerders van Wolkenveld.
De servers en databases loggen beheerderssessies, configuratiewijzigingen en foutmeldingen.
Elke logregel bevat het tijdstip, de gebruiker of het systeem, de klant waarop de handeling betrekking had en de uitkomst.

## 3 Opslag en bescherming

Alle logregels worden direct doorgestuurd naar een centraal logplatform dat los staat van de productieomgeving.
Logregels kunnen op het logplatform niet worden gewijzigd of verwijderd; alleen de CISO en twee aangewezen engineers van Operations hebben leesrechten.
Logregels worden twaalf maanden bewaard en daarna automatisch verwijderd.

## 4 Beoordeling en alarmering

Het logplatform geeft automatisch een alarm bij afwijkende patronen, zoals veel mislukte inlogpogingen op één account of een export van uitzonderlijk veel gegevens.
De dienstdoende engineer beoordeelt alarmen binnen een uur, ook buiten kantoortijd.
Elke werkdag kijkt een engineer van Operations het overzicht van de alarmen van de afgelopen dag na en legt vast wat ermee is gedaan.
Een alarm dat op een beveiligingsincident wijst, wordt behandeld volgens de Procedure datalekken.

## 5 Inzicht voor klanten

Een auditlog dat klanten zelf in de applicatie kunnen inzien, is gepland maar nog niet beschikbaar.
Tot die tijd levert Wolkenveld op verzoek van de beheerder van een klant een export van de logregels van die klant over een opgegeven periode.
In 2026 is zo'n export vier keer aangevraagd.

## 6 Capaciteit en beschikbaarheid

Operations bewaakt continu het gebruik van rekenkracht, geheugen, databaseverbindingen en opslag van de productieomgeving.
Bij een gebruik van 75 procent maakt het monitoringsysteem automatisch een ticket aan voor Operations; bij 90 procent volgt een alarm aan de dienstdoende engineer.
Elke maand bespreekt de hoofd Operations de capaciteit in het operationeel overleg, met een verwachting voor de komende zes maanden op basis van de groei van het aantal klanten.
De uitkomst en de besloten uitbreidingen worden vastgelegd in het verslag van dat overleg.
De beschikbaarheid van de dienst wordt elke minuut van buitenaf gemeten; klanten zien de actuele status op de statuspagina.

## 7 Herziening

Dit document wordt elk jaar herzien door de hoofd Operations.
