---
title: |
    ![](zkvi-logo.png){width=200px}

    Technische specificatie ZKVI data export
subtitle: |
    Begeleidend schrijven bij EPD data export uit ZKVI voor participerende ziekenhuizen
date: 2023-12-27
lang: nl
author: 'Ministerie van Volksgezondheid, Welzijn en Sport'
author-meta: 'Tekst: Niels Hatzmann, Dennis van Zuijlekom. Vormgeving, fotografie en realisatie: Dennis van Zuijlekom'
description: |
    Beschrijving van data-formaten en structuren behorend bij ZKVI EPD data export COVID-19 vaccinatiecampagnes (2021-2023)
abstract: |
    Dit document beschrijft in hoofdlijnen het ZKVI systeem en bevat dataspecificaties van de gegevens die in de exportbestanden zijn aangeleverd.

documentclass: report
geometry:
    - a4paper
    - margin=2cm
    - heightrounded
toc: true
toccolor: blue
numbersections: true
header-includes: |
    \usepackage{fancyhdr}
    \pagestyle{fancy}
    \fancyhead[LO,LE]{\rightmark}
    \fancyhead[CO,CE]{}
    \fancyfoot[LO,LE]{\emph{}}
    \fancyfoot[CO,CE]{}
    \fancyfoot[LE,RO]{\thepage}
    \fancypagestyle{plain}{\pagestyle{fancy}}
    \usepackage{float}
    \let\origfigure\figure
    \let\endorigfigure\endfigure
    \renewenvironment{figure}[1][2] {
        \expandafter\origfigure\expandafter[H]
    } {
        \endorigfigure
    }
output:
  pdf_document:
    keep_tex: yes
---

<!---
Markdown documenten naar PDF converteren met pandoc:

`pandoc --pdf-engine=xelatex -s -o document.pdf document.md`
--->

Over ZKVI {#about}
==================

ZKVI[^ZKVI-Afkorting] is registratiesoftware voor COVID-19 vaccinaties. Het is
een lichtgewicht EPD[^EPD-Afkorting] systeem gemaakt om snel, efficiënt en op
grote schaal medische gegevens van personen te kunnen registreren aangaande hun
vaccinatie, in het kader van een eventuele noodopschaling en massa-vaccinatie,
ter aanvulling van de vaccinatiecapaciteit van de GGD'en[^GGD-Afkorting].

ZKVI werd door stichting Dutch Hospital Data ter beschikking gesteld aan de
deelnemende Nederlandse ziekenhuizen aan de vaccinatiecampagnes tussen 2021 en
2023 gedurende de COVID-19 pandemie. Het platform is van mei 2021 tot 1
augustus 2023 in gebruik geweest.

De software is gebouwd door het *programma RDO*[^RDO-Afkorting] (de oude
benaming van de afdeling die tegenwoordig "*iRealisatie*" heet), onderdeel van
de DI/CIO[^DICIO-Afkorting] van het Ministerie van VWS[^VWS-Afkorting]. Op
termijn zal deze software als open source vrij beschikbaar worden gemaakt.

## Beëindiging inzet {#einde}

Vanaf 1 augustus 2023 was het niet meer mogelijk om nieuwe vaccinatiedossiers
op te voeren in ZKVI. Het platform is uitgeschakeld en de informatie in het
systeem wordt overgedragen aan de organisaties die het gebruikt hebben.

Data export: Aanlevering/overdracht {#overdracht}
====================================================

ZKVI bevat de vaccinatiedossiers van de zorgmedewerkers, cliënten, en/of
passanten van diverse ziekenhuizen en zorgaanbieders. De bewaarplicht voor de
medische dossiers in ZKVI ligt bij de deelnemende ziekenhuizen en
zorgaanbieders. In overleg is besloten de gegevens vanuit DHD aan de
deelnemende ziekenhuizen en zorgaanbieders over te dragen.

## Via (versleutelde) e-mail {#secure-mail}

De desbetreffende data wordt op een veilige manier naar het ziekenhuis of de
zorgaanbieder verzonden. Hiervoor wordt een *tweemaal* versleuteld `.zip`
bestand via secure mail gedeeld met de opgegeven contactpersoon. Het
versleutelde bestand bevat een tweede `zip` bestand, tevens versleuteld met
**hetzelfde wachtwoord**. In dit tweede versleutelde bestand zitten individuele
`PDF`[^PDF-Afkorting], `XML`[^XML-Afkorting] en `JSON`[^JSON-Afkorting]
documenten per gevaccineerd persoon, en (idealiter) één `CSV`[^CSV-Afkorting]
bestand met *alle* geregistreerde vaccinatiedata van de desbetreffende
zorgaanbieder.

De reden voor de dubbele versleuteling is omdat een *enkele* versleuteling
slechts de *inhoud* van de documenten beschermt, niet de *bestandsnamen* (o.a.
de BSN's). Tweemaal inpakken en versleutelen beschermt óók de bestandsnamen.
Zie de uitleg bij het [referentiebestand](#reference) voor meer informatie
hierover.

Wanneer er afwijkingen zijn geconstateerd voor wat betreft dubbele
registraties, bevat het archief een *extra* map[^Map-Uitleg] met door ZKVI
gesuggereerde correcties op de aangetroffen dossiers.

Separaat wordt via de beveiligde messaging app *Signal*[^Signal-link] het
benodigde wachtwoord gedeeld met de bij DHD bekende contactpersoon, of
eventueel telefonisch doorgegeven. Na overdracht en bevestiging dat het
archiefbestand succesvol is geopend en de data leesbaar is, vernietigen wij de
wachtwoordinformatie en de data en wordt de overdracht als compleet beschouwd.

## Via Archive-IT {#archive-it}

Indien uw organisatie heeft gekozen voor de *Archive-IT* oplossing, dan is uw
data aangeleverd aan Archive-IT, in dezelfde in dit document beschreven
formaten.

## Via fysieke datadrager {#usbstick}

In het geval uw organisatie heeft gekozen voor de *data via datadrager
(USB-stick)* oplossing, dan ontvangt u *twee* (verschillende typen) USB-sticks
met op beide **identieke** data.

Merk hierbij op dat het **expliciete** advies van ZKVI is om de data op de
USB-sticks *zo snel mogelijk* over te zetten op een opslagmedium geschikt voor
**lange termijn opslag**, indien uw enige doel is om de data te *archiveren*.
USB-sticks zijn hier ongeschikt voor en kunnen (óók bij inactiviteit) langzaam
degraderen waardoor de data erop kan beschadigen en/of zelfs geheel onleesbaar
kan worden.

### Kenmerken USB-sticks

De USB-sticks zijn ieder voorzien van een uniek identificerend label, welke
bestaat uit twee cijfers (`01` t/m `99`) en een lettercode (`A` óf `B`) om aan
te duiden welk van de types USB-stick het betreft.

* USB-stick **`A`** met **\textcolor{red}{rode hanger}** is van het type *Sandisk Ultra USB3.0 Flash Drive 32GB*
* USB-stick **`B`** met **\textcolor{blue}{blauwe hanger}** is van het type *Samsung Bar Plus 32GB Titanium*

Bijvoorbeeld, indien uw organisatie (de willekeurige) cijfercode `09` heeft
toegewezen gekregen, dan ontvangt u van ons de USB-sticks **\textcolor{red}{09A}** én
**\textcolor{blue}{09B}**.

USB-sticks met **\textcolor{DarkOrchid}{paarse hangers}** zijn enkel voor test-
en demonstratie-doeleinden en bevatten het referentiebestand en de daar
bijbehorende herstel-informatie.

![USB-sticks 01 A+B t/m 08 A+B](usbsticks_01ab-08ab.png){width=50%}

De interne serienummers van de USB-sticks worden separaat aan u gecommuniceerd.

### Kwaliteitscontrole

Voorafgaand aan het formatteren zijn alle USB-sticks getest middels
`badblocks`[^badblocks-manpage], waarbij op dat moment geen fouten zijn
geconstateerd.

### Partitionering en Bestandssysteem

De USB-sticks zijn ieder voorzien van een FAT32 partitionering en
VFAT[^VFAT-link] bestandssysteem, compatibel met de meeste gangbare versies van
Microsoft Windows en vrijwel ieder ander recent besturingssysteem.

Ter referentie, onderstaand zijn de partitie-layouts van één van deze beide
typen USB-sticks, mocht dit in de toekomst nodig zijn voor data-recovery
doeleinden.

#### Sandisk Ultra USB3.0 Flash Drive 32GB

```
Disk /dev/sdc: 28.65 GiB, 30765219840 bytes, 60088320 sectors
Disk model:  SanDisk 3.2Gen1
Units: sectors of 1 * 512 = 512 bytes
Sector size (logical/physical): 512 bytes / 512 bytes
I/O size (minimum/optimal): 512 bytes / 512 bytes
Disklabel type: dos
Disk identifier: 0x9ffa10c6

Device     Boot Start      End  Sectors  Size Id Type
/dev/sdc1  *     2048 60088319 60086272 28.7G  b W95 FAT32
```

#### Samsung Bar Plus 32GB Titanium

```
Disk /dev/sdc: 29.88 GiB, 32080200192 bytes, 62656641 sectors
Disk model: Flash Drive
Units: sectors of 1 * 512 = 512 bytes
Sector size (logical/physical): 512 bytes / 512 bytes
I/O size (minimum/optimal): 512 bytes / 512 bytes
Disklabel type: dos
Disk identifier: 0x60a36ea9

Device     Boot Start      End  Sectors  Size Id Type
/dev/sdc1  *     2048 62656640 62654593 29.9G  b W95 FAT32
```

### Extra: PAR2 bestanden

Naast het in dit document beschreven versleutelde zipbestand worden op de
USB-sticks *extra* bestanden meegeleverd die *niet* meegeleverd worden bij de
overige aanlevermethoden. Het gaat hierbij om zogenaamde
`parchive`[^parchive-link] bestanden. Dit zijn bestanden met (100%)
herstel-informatie die betrekking hebben op het (versleutelde) zipbestand, die
mogelijk uitkomst kunnen bieden bij eventuele langzame corruptie (degradatie)
van het zipbestand over tijd.

Met behulp van de `.par2` bestanden is het oorspronkelijke (versleutelde)
zipbestand te herstellen of zelfs volledig te reconstrueren, in het geval het
originele zipbestand compleet onleesbaar is geworden of geheel ontbreekt.

![Inhoud van USB-sticks 01A en 01B](usbstick-01ab-toc.png){width=42%}

Indien u het zipbestand overzet en uitgepakt heeft op een eigen opslagmedium en
heeft geverifieerd dat de data leesbaar is, kunt u de PAR2 bestanden
vernietigen, deze zijn niet (meer) nodig.

### Verpakking en aanlevering van de USB-sticks

Na het aanmaken en plaatsen van de geëxporteerde data op de USB-sticks zijn
deze in een zogenaamde *tamper evident seal<!-- bayaya --> bag* verzegeld. Het
unieke nummer van dit zakje wordt aan u gecommuniceerd samen met een rapport
over uw aangeleverde data, waarmee u de integriteit van de aangeleverde data
kunt verifiëren.

![Verzegelde Tamper Evident Sealbag (voorzijde)](tamper_evident_key_sealbag-voorkant.png){width=42%}

![Verzegelde Tamper Evident Sealbag (achterzijde)](tamper_evident_key_sealbag-achterkant.png){width=42%}

In het geval van manipulatie verschijnt de tekst “**OPENED**” en “**STOP**”.

![Gemanipuleerde Tamper Evident Sealbag (voorzijde)](tamper_evident_key_sealbag-voorkant-tampered.png){width=42%}

De verzegelde tamper evident seal<!-- bayaya --> bags zijn verpakt in een
luchtkussen-envelop (formaat 250×340mm), voorzien van
\textcolor{ForestGreen}{groene security tape}. Deze tape is (circa) iedere 30cm
voorzien van opvolgende en unieke nummers in een \textcolor{VioletRed}{roze
vlak}. De nummer-reeks die voor u van toepassing is wordt separaat aan u
gecommuniceerd. Daarnaast is de envelop voorzien van één \textcolor{Red}{rode
sticker} met een uniek nummer. Ook dit nummer wordt separaat aan u
gecommuniceerd.

![Luchtkussen-envelop met Security Tape en sticker](luchtkussen-envelop-met-security-tape.png){width=75%}

In het geval van manipulatie van deze tape, verschijnt de tekst “**OPEN**” en
“**VOID**”.

![Verzegeling met Security Tape](security-tape.png){width=75%}

![Gemanipuleerde Security Tape (1)](security-tape-tampered-1.png){width=75%}

![Gemanipuleerde Security Tape (2)](security-tape-tampered-2.png){width=75%}

Omwille van enige discretie is de verzegelde envelop met groene security tape
verpakt in een extra A4-formaat buiten-envelop met een neutraal en minder
opvallend karakter.

De rechter-onderhoek van deze envelop is voorzien van een kleine
\textcolor{Red}{rode sticker} met een nummer welke correspondeert met het
nummer op de \textcolor{Red}{rode sticker} in de verzegelde binnen-envelop.

![Neutrale envelop (A4)](neutrale-a4-monster-envelop.png){width=75%}

De USB-sticks worden verzonden via aangetekende koerierspost aan de
contactpersoon binnen uw organisatie, waarbij de contactpersoon zich dient te
kunnen identificeren bij de overdracht. Desgewenst kan de koerier zich óók
identificeren.

Separaat wordt het wachtwoord van het zipbestand op de USB-stick gecommuniceerd
aan de contactpersoon, dit kan via fysieke (aangetekende) koerierspost, veilige
mail, Signal, of telefonisch/SMS.

Controleer de verpakking en seal<!-- bayaya --> bags zorgvuldig op
beschadigingen en/of onregelmatigheden. Controleer daarbij niet enkel de
verzegeling, maar álle randen van de verpakkingen. Neem zo snel mogelijk
[contact](#contact) op met de ZKVI helpdesk en/of DHD indien u afwijkingen
constateert, óók bij twijfel. Gebruik de foto's in dit document voor een
visuele referentie.

Aandachtspunten bij data
=========================

Sommige veldinhoud verdiend extra uitleg en/of achtergrondinformatie.
Onderstaand belangrijke informatie over de diverse datapunten.

## Datums en tijdstippen

Datums zijn in ZKVI genoteerd als JAAR-MAAND-DAG, bijvoorbeeld `2022-09-30`
voor 30 september 2022.

In het geval van tijdstippen is de genoemde tijd in lokale, Nederlandse tijd
(CET/CEST) en als UUR:MINUUT:SECONDE in 24-uurs formaat, bijvoorbeeld
`13:37:04` voor zeven minuten en 4 seconden over half twee in de middag.

## Deduplicatie van dubbele records

Door een programmeerfout in ZKVI, die lange tijd in de applicatie heeft
gezeten, bleek het mogelijk om per abuis dubbele vaccinatiedossiers aan te
maken. Dit kon bijvoorbeeld gebeuren door meermaals dezelfde dossiers compleet
te melden. Hiervoor hebben wij een preventieve correctieslag gemaakt en u het
resultaat daarvan aangeleverd in uw data-export. Indien dit probleem bij uw
instelling is geconstateerd heeft u een *extra* gededupliceerd CSV bestand
ontvangen en daarnaast een map met gecorrigeerde dossiers. Deze dossiers zijn
ontdubbeld als de vaccinatiedatum van de betrokkene op dezelfde dag of binnen
één week is opgegeven. Omdat dit ook legitieme correcties van foutief
aangeleverde data kan betreffen, is de laatst aangeboden vaccinatieregistratie
als de juiste beschouwd. U kunt dit zelf controleren door de verschillen tussen
de volledige CSV en de gededupliceerde te bekijken en wij raden u aan om dit
zorgvuldig te controleren.

## HPK-codes en vaccinnamen

De gebruikte vaccins worden aangeduid met een HPK[^HPK-Afkorting]-code,
vaccinnaam en batchnummer. De volledige reeks van in Nederland gebruikte
HPK-codes binnen ZKVI is te vinden op hpkcode.nl[^hpkcode-link].

Ter referentie en voor uw archief is een recente kopie van het op hpkcode.nl
aangeboden JSON bestand bijgesloten bij deze documentatie. Tevens is de
hpkcode.nl website in de *Wayback Machine* van *Internet Archive*[^IA-link]
aangeboden voor online archivering, in het geval de hpkcode.nl website in de
toekomst mocht verdwijnen.

## Meerdere vaccinaties per persoon

Sommige zorgverleners hebben in meerdere vaccinatiecampagnes meegedaan
gedurende de totale looptijd van ZKVI. Het is mogelijk dat hierbij dezelfde
personen gevaccineerd zijn, voor een nieuwe (herhaal)prik in hun
vaccinatieschema. Let op dat de PDF documenten van deze personen uit meerdere
pagina's zullen bestaan. Daarnaast zullen de CSV, JSON en XML bestanden
meerdere records bevatten.

## Notities/bijzonderheden {#Notities}

Het `note` veld is gebruikt voor aantekeningen van de zorgverlener aangaande de
cliënt. Denk hier bijvoorbeeld aan eventuele allergieën, gebruik van medicatie,
antwoorden op gezondheidsvragen en/of de gezondheidstoestand, etc. **Dit veld
was een vrij invoerveld in de applicatie en kan enters bevatten en doorgaan op
een volgende regel in het CSV bestand.**

## Personalia

Het burgerservicenummer dat wordt gebruikt, is op het moment van vaccinatie
gecontroleerd via een koppeling met de basisregistratie personen. Om dubbele en
mogelijk incorrecte registratie te voorkomen is in het dossier alleen de naam,
geboortedatum en het BSN opgenomen. Aanvullende gegevens kunnen met behulp van
het BSN worden opgevraagd via de bij de desbetreffende zorgverlener gangbare
informatiebronnen.

## Selectiecriterium

Dit betreft de indicatie waarop de cliënt is geselecteerd om in aanmerking te
kunnen komen voor vaccinatie. Dit kan op basis van:

* Medische gronden (`Medical`), zoals bijvoorbeeld personen die een hoger
  gezondheidsrisico lopen bij COVID-besmetting.
* Beroepsmatige gronden (`Occupational`), bijvoorbeeld voor zorgprofessionals
  die in aanraking komen met zwakkeren, of een verhoogd besmettingsrisico
  lopen.
* Leeftijd (`Age`) voor de ouderen van dagen.
* Ongespecificeerd (`Unspecified`) wanneer er geen specifieke reden is
  opgegeven.

## Vaccinatienummer

In het vaccinatierecord zit een zogenaamd `vaccination_number` met een getal.
Dit betreft het nummer van de vaccinatie die bij de cliënt is gezet *op basis
van informatie van de cliënt zelf*. In veel gevallen zal dit `3` zijn, omdat
veel gevaccineerden reeds een afgeronde basisserie van twee vaccinaties hebben
ontvangen, en voor hun booster/herhaalprik via de aan ZKVI deelnemende
zorgverlener zijn gevaccineerd. Bij een `0` is dit gegeven onbekend.

Dataformaten en technische specificatie {#specs}
================================================

## CSV databestanden {#CSV}

Het archief bevat één CSV bestand met als bestandsnaam de
AGB[^AGB-Afkorting]-code van de desbetreffende instelling, bijvoorbeeld
`76000042.csv`. Dit bestand bevat *alle* onder die AGB-code succesvol
geregistreerde vaccinaties. Het is een punt-komma gescheiden lijst met op
iedere rij een vaccinatieregistratie, in sommige gevallen gesplitst over
meerdere rijen (zie het [Notities/bijzonderheden veld](#Notities)). De
kolomnamen (de *header*) staan beschreven in [de PDF sectie](#PDF). **Dit
bestand bevat de meest volledige dataset.**

![CSV voorbeeldbestand](voorbeeldbestand-CSV.png){width=75%}

Daarnaast is in de meeste gevallen een *tweede* CSV databestand bijgesloten,
met een bestandsnaam beginnend met de AGB-code van desbetreffende zorgaanbieder
**aangevuld met `.dedup.csv`**, bijvoorbeeld `76000042.dedup.csv`. Dit bestand
bevat een *opgeschoonde* variant van de records in het volledige databestand.
Bij het analyseren van de data is gebleken dat sommige invoer dubbel is gedaan
en dat dit tijdens het moment van opvoeren niet voldoende is gedetecteerd en/of
afgevangen in de software. Het gaat hier om vaccinatieregistraties met dezelfde
vaccinatiedatum. Deze zijn ontdubbeld en het resultaat hiervan is het `dedup`
CSV bestand.

![CSV voorbeeldbestand dedupliceerd](voorbeeldbestand-CSV.dedup.png){width=75%}

## PDF databestanden {#PDF}

Het PDF databestand bevat vaccinatiegegevens van één enkele cliënt. De naam van
het PDF document is het BSN van de betrokkene, bijvoorbeeld `999990159.pdf`. In
de onderstaande afbeeldingen zijn een voorbeeld dossier en uitleg per veld
opgenomen:

![PDF voorbeeldbestand](voorbeeldbestand-PDF.png){width=70%}

![Dataspecificatie van PDF voorbeeldbestand](voorbeeldbestand-dataspecificatie-PDF.png){width=70%}

De `keys` zijn tevens de gebruikte kolomnamen in [het CSV bestand](#CSV).

Indien een cliënt méérdere vaccinaties heeft ontvangen, bevat het PDF document
*pér vaccinatiemoment* een dergelijke set van de bovenstaande key/value-paren.

Het PDF document bevat zogenaamde *embedded data*, zichtbaar met iedere
recente/moderne PDF document viewer. Bijgesloten in hetzelfde bestand zijn
tevens het [JSON](#JSON) en het [XML](#XML) bestand. Indien gewenst kunt u deze
delen met de desbetreffende cliënt of als los document opnemen in hun
EPD/PGO[^PGO-Afkorting]. Dit bestand is *direct* afgeleid van de data in het
CSV bestand en is op *individueel* cliënt-niveau het meest volledig.

## JSON databestanden {#JSON}

Dit bestand is opgesteld in het HL7[^HL7-Afkorting] FHIR[^FHIR-Afkorting] (R5)
dataformaat, specifiek: de *immunization resource*[^FHIR-docs] in JSON formaat.
Deze resource bevat de minimale hoeveelheid data voor het opstellen van een
dergelijk vaccinatie event.

Het bestand bevat vaccinatiegegevens van één enkele cliënt. Het is tevens
slechts een **subset** van de data die in de CSV (en PDF) is opgenomen. De
datastructuren en bijbehorende beschrijvingen zijn gedocumenteerd op de FHIR
website. De naam van het JSON document is het BSN van de betrokkene,
bijvoorbeeld `999990159.json`.

Indien de betrokkene meerdere vaccinaties heeft ontvangen, bevat de JSON
meerdere records.

![FHIR voorbeeldbestand](voorbeeldbestand-FHIR.png){width=60%}

## XML databestanden {#XML}

Dit bestand is vrijwel identiek aan het FHIR JSON bestand, maar geformatteerd
als XML. Ook dit bestand bevat slechts een **subset** van de volledige
informatie in de CSV. Ook dit bestand is zeer minimaal van opzet met enkel de
data die noodzakelijk is voor het vaststellen van een vaccinatie event. De naam
van het XML document is het BSN van de betrokkene, bijvoorbeeld
`999990159.xml`.

![XML voorbeeldbestand](voorbeeldbestand-XML.png){width=60%}

Indien de betrokkene meerdere vaccinaties heeft ontvangen, bevat de XML
meerdere records.

## Export Rapport

Los van de aangeleverde data ontvangt u tevens van ons een rapport met een
overzicht van uw data en informatie over het versleutelde zipbestand. Samen met
de tellingen van verwerkte en aangeleverde records, cliënten en bestanden bevat
het ook zogenaamde SHA256 hashes (checksums) van de CSV bestanden, waarmee u
eventueel de integriteit van deze bestanden kunt verifiëren.

Indien er sprake is geweest van duplicaat dossiers, en wij een deduplicatie
voor u hebben uitgevoerd, bevat dit rapport enkele details aangaande deze
deduplicatie.

![Export Report voorbeeldbestand](76000042-export-report.txt.png){width=75%}

Referentiebestand en voorbeelden {#reference}
=============================================

Voor demonstratie/instructie-doeleinden en/of integratietests is een
referentiebestand samengesteld. Dit bestand bevat de voorbeelddata van de
fictieve AGB-code `76000042`, die ook in dit document is gebruikt. Het is
bedoeld om als testset te kunnen gebruiken, zonder dat dit daadwerkelijk
herleidbare persoonsgegevens bevat. Het `.zip` bestand met de referentiedata
is, net zoals het uiteindelijke productie-bestand, tweemaal versleuteld
ingepakt en voorzien van een wachtwoordbeveiliging. Dit is niet omdat het
vertrouwelijk is (in tegendeel zelfs), enkel voor het kunnen testen van
techniek, workflows, processen en/of procedures.

Het wachtwoord voor het referentiebestand is: **`CorrectPaardBatterijNietje`**

![Inhoud versleutelde zip bestand na 1x versleuteling](zipbestand-1x-toc.png){width=42%}

![Inhoud versleutelde zip bestand na 2x versleuteling](zipbestand-2x-toc.png){width=42%}

Het referentiebestand bevat in dit geval twee mappen, de hoofdmap met als naam
de AGB-code van de instelling, en daaronder een submap `dedup` met alle
gededupliceerde dossiers. In dit geval bevat dit één enkel gededupliceerd
dossier. Onder de hoofdmap zitten de twee CSV bestanden en alle dossiers.

![Inhoud en mappenstructuur referentiebestand](referentiebestand-dirtree.png){width=42%}

Gegevensdeling met het RIVM
===========================

In de CSV en PDF documenten is voor iedere gevaccineerde een SHA256 hash
opgenomen van hun registratiedata. Dit is een met het RIVM[^RIVM-Afkorting]
afgesproken hashfunctie die records onderling tussen ZKVI en RIVM
CIMS[^CIMS-Afkorting] eenduidig kan identificeren. Deze hash is voor *iedere*
gevaccineerde berekend, ongeacht of de data daadwerkelijk is gedeeld.

Voor de betrokkenen die toestemming hebben gegeven om hun vaccinatiedata met
het RIVM te delen, is deze op het aangegeven exportmoment, `rivm_exported_at`,
verzonden naar het RIVM, in hun `DPV_161` aanleverstandaard. Voor de
betrokkenen die geen toestemming hebben gegeven om data te delen, zal de kolom
`rivm_exported_at` leeg zijn.

Contactpersonen {#contact}
==========================

Voor eventuele vragen naar aanleiding van dit document, de data export, en/of
verdere technische ondersteuning zijn de onderstaande personen bereikbaar:

* Stichting Dutch Hospital Data
    * Jos van Helvoirt [vanhelvoirt@dhd.nl](mailto:vanhelvoirt@dhd.nl), Manager DHD Team Dataverzameling
    * ZKVI Helpdesk [helpdesk@zkvi.nl](mailto:helpdesk@zkvi.nl) voor technische ondersteuning
* Ministerie van VWS, DICIO
    * Stephano Marshall [sv.marshall@minvws.nl](mailto:sv.marshall@minvws.nl), Product owner vaccinaties en uitzonderingsroutes

<!--- Gebruikte Afkortingen -->
[^AGB-Afkorting]: Algemeen GegevensBeheer
[^CIMS-Afkorting]: COVID-vaccinatie Informatie- en Monitoringssysteem
[^CSV-Afkorting]: Comma-separated values
[^DICIO-Afkorting]: Directie Informatiebeleid / Chief Information Officer
[^EPD-Afkorting]: Elektronisch Patiëntendossier
[^FHIR-Afkorting]: Fast Healthcare Interoperability Resources
[^GGD-Afkorting]: Gemeentelijke/Gemeenschappelijke Gezondheidsdienst
[^HL7-Afkorting]: Health Level Seven
[^HPK-Afkorting]: Handels Product Kenmerken
[^JSON-Afkorting]: JavaScript Object Notation
[^PDF-Afkorting]: Portable Document Format
[^PGO-Afkorting]: Persoonlijke gezondheidsomgeving
[^RDO-Afkorting]: Realisatie Digitale Ondersteuning
[^RIVM-Afkorting]: Rijksinstituut voor Volksgezondheid en Milieu
[^VWS-Afkorting]: Volksgezondheid, Welzijn en Sport
[^XML-Afkorting]: Extensible Markup Language
[^ZKVI-Afkorting]: Ziekenhuizen Kunnen Vaccinaties Invoeren

<!--- Voetnoten en referenties -->
[^badblocks-manpage]: [https://linux.die.net/man/8/badblocks](https://linux.die.net/man/8/badblocks)
[^FHIR-docs]: [https://www.hl7.org/fhir/immunization.html](https://www.hl7.org/fhir/immunization.html)
[^hpkcode-link]: [https://hpkcode.nl/](https://hpkcode.nl/)
[^IA-link]: [https://archive.org/](https://archive.org/)
[^Map-Uitleg]: Ook wel: *folder* of *directory* genoemd
[^parchive-link]: [https://en.wikipedia.org/wiki/Parchive](https://en.wikipedia.org/wiki/Parchive)
[^Signal-link]: [https://signal.org/](https://signal.org/)
[^VFAT-link]: [https://en.wikipedia.org/wiki/File_Allocation_Table#VFAT](https://en.wikipedia.org/wiki/File_Allocation_Table#VFAT)

