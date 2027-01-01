# ICT-beheerhandboek

Brinkvaart Logistiek B.V., in samenwerking met Kaderveld ICT B.V.
Versie 4.0, 20 december 2026. Goedgekeurd door de IT-manager. Eigenaar: IT-manager.

## 1 Werkinstructies

De werkinstructies voor het beheer van servers, netwerk, back-ups en werkplekken staan in dit handboek en in de kennisbank van Kaderveld ICT, waar de IT-medewerkers van Brinkvaart ook toegang toe hebben.

## 2 Bedrijfsmiddelen

De lijst van bedrijfsmiddelen (servers, netwerkapparatuur, werkplekken, handscanners en tablets) wordt door Kaderveld ICT bijgehouden. Voor ongeveer 40 procent van de bedrijfsmiddelen is geen eigenaar bij Brinkvaart ingevuld, en informatie (zoals klantgegevens en vrachtdocumenten) staat niet op de lijst.

## 3 Capaciteit

Kaderveld ICT bewaakt de schijfruimte, het geheugen en de belasting van de servers en het netwerk, rapporteert daarover maandelijks, en breidt uit zodra een grens van 80 procent wordt bereikt of de groei dat voorspelt.

## 4 Virussen en updates

Op alle servers en werkplekken draait een centraal beheerde virusscanner, en e-mail wordt gefilterd op schadelijke bijlagen en links. Kaderveld ICT installeert elke maand de beveiligingsupdates op servers en werkplekken, kritieke updates binnen 72 uur, en laat elk kwartaal een kwetsbaarheidsscan uitvoeren waarvan het rapport naar de IT-manager gaat.

## 5 Configuratie

Er zijn geen vastgelegde standaardconfiguraties voor servers, werkplekken en netwerkapparatuur; elke beheerder richt systemen in op zijn eigen manier.

## 6 Werkplekken en laptops

Werkplekken en laptops krijgen hun updates via Kaderveld ICT en vergrendelen na 10 minuten. Laptops en telefoons zijn niet opgenomen in een beheersysteem, zodat een verloren apparaat niet op afstand kan worden gewist.

Software op servers wordt alleen door Kaderveld ICT geïnstalleerd na een goedgekeurde wijziging. Medewerkers van de planning hebben lokale beheerrechten op hun pc en kunnen zelf software installeren.

Afgeschreven pc's en handscanners worden zonder de gegevens te wissen meegegeven aan een opkoper.

## 7 Back-ups

Kaderveld ICT maakt elke nacht een back-up van de servers en bewaart die 30 dagen op een aparte locatie. Elk kwartaal wordt een hersteltest gedaan en het resultaat vastgelegd.

## 8 Logging en bewaking

Aanmeldingen, beheerhandelingen en firewallmeldingen worden centraal verzameld en 6 maanden bewaard. Niemand bekijkt deze logbestanden regelmatig; ze worden alleen gebruikt als er al een incident is. Er is geen bewaking op afwijkend gedrag van netwerk, systemen of gebruikers.

Alle servers en netwerkapparatuur halen hun tijd van de domeincontroller, die zijn tijd krijgt van een externe tijdbron.

## 9 Netwerk

Het netwerk is afgeschermd met een firewall die Kaderveld ICT beheert; alleen de verbindingen die nodig zijn staan open, en de instellingen worden elk half jaar doorgelopen. Met de internetproviders is een servicecontract met een hersteltijd van 4 uur en bescherming tegen DDoS-aanvallen afgesproken; Kaderveld ICT controleert maandelijks of de afspraken worden gehaald.

Het kantoornetwerk, het magazijnnetwerk met de handscanners en het gastennetwerk vormen samen één netwerk, zonder scheiding.

Internetverkeer van werkplekken loopt via een filter van Kaderveld ICT dat bekende schadelijke en ongewenste websites blokkeert.

## 10 Versleuteling

Verbindingen met het TMS en de SFTP-server zijn versleuteld, en de schijven van laptops zijn versleuteld met BitLocker. Er zijn geen regels voor wanneer versleuteling nodig is of voor het beheer van sleutels; de herstelsleutels van BitLocker staan in een spreadsheet op de schijf van de IT-afdeling.

## 11 Wijzigingen

Wijzigingen aan servers, netwerk en applicaties worden aangevraagd bij de servicedesk, beoordeeld en goedgekeurd door het wijzigingsoverleg van Brinkvaart en Kaderveld ICT, getest waar dat kan, en vastgelegd in het wijzigingslog.

## 12 Penetratietest

De penetratietest van december 2026 is vooraf afgestemd met de directie en Kaderveld ICT, uitgevoerd buiten de piekuren van het magazijn en beperkt tot de afgesproken systemen.
