# Change Log

## [Unreleased](https://github.com/91divoc-ln/harrie-5/tree/HEAD)

[Full Changelog](https://github.com/91divoc-ln/harrie-5/compare/v1.3.2...HEAD)

**Closed issues:**

- Enrich big should not require bsn\_validate [\#148](https://github.com/91divoc-ln/harrie-5/issues/148)
- Export file opgeven.  [\#147](https://github.com/91divoc-ln/harrie-5/issues/147)
- Loggen waarom de export faalt [\#146](https://github.com/91divoc-ln/harrie-5/issues/146)
- POST with data as `json` rather than `data` [\#144](https://github.com/91divoc-ln/harrie-5/issues/144)
- missing wsdl for prod [\#142](https://github.com/91divoc-ln/harrie-5/issues/142)
- Exporter feature voor RIVM [\#73](https://github.com/91divoc-ln/harrie-5/issues/73)

**Merged pull requests:**

- Save exported data to file and detailed warning messages [\#150](https://github.com/91divoc-ln/harrie-5/pull/150) ([renzenicolai](https://github.com/renzenicolai))
- Removed arg validation, fixes \#148 [\#149](https://github.com/91divoc-ln/harrie-5/pull/149) ([Engelbarts](https://github.com/Engelbarts))
- fixes \#144 [\#145](https://github.com/91divoc-ln/harrie-5/pull/145) ([wasperen](https://github.com/wasperen))
- added wsdl for prod [\#143](https://github.com/91divoc-ln/harrie-5/pull/143) ([wasperen](https://github.com/wasperen))
- Rebuild venv [\#122](https://github.com/91divoc-ln/harrie-5/pull/122) ([helmo](https://github.com/helmo))

## [v1.3.2](https://github.com/91divoc-ln/harrie-5/tree/v1.3.2) (2021-01-27)
[Full Changelog](https://github.com/91divoc-ln/harrie-5/compare/v1.3.1...v1.3.2)

**Closed issues:**

- Export testen en voorzien van opschoning [\#136](https://github.com/91divoc-ln/harrie-5/issues/136)
- Data normalisatie en opschonen [\#135](https://github.com/91divoc-ln/harrie-5/issues/135)

**Merged pull requests:**

- final fixes [\#141](https://github.com/91divoc-ln/harrie-5/pull/141) ([wasperen](https://github.com/wasperen))

## [v1.3.1](https://github.com/91divoc-ln/harrie-5/tree/v1.3.1) (2021-01-27)
[Full Changelog](https://github.com/91divoc-ln/harrie-5/compare/v1.3.0...v1.3.1)

**Merged pull requests:**

- fixes with Anne Jan [\#139](https://github.com/91divoc-ln/harrie-5/pull/139) ([wasperen](https://github.com/wasperen))

## [v1.3.0](https://github.com/91divoc-ln/harrie-5/tree/v1.3.0) (2021-01-27)
[Full Changelog](https://github.com/91divoc-ln/harrie-5/compare/v1.2.8...v1.3.0)

**Closed issues:**

- Iets met testgegevens [\#133](https://github.com/91divoc-ln/harrie-5/issues/133)
- \(Validate\) received insufficient data to validate against [\#112](https://github.com/91divoc-ln/harrie-5/issues/112)
- Dubbele velden [\#32](https://github.com/91divoc-ln/harrie-5/issues/32)
- Plugins inventarisatie [\#24](https://github.com/91divoc-ln/harrie-5/issues/24)

**Merged pull requests:**

- added logic in class ExportRow [\#137](https://github.com/91divoc-ln/harrie-5/pull/137) ([wasperen](https://github.com/wasperen))
- AGB code opschonen via regex [\#134](https://github.com/91divoc-ln/harrie-5/pull/134) ([meneerhenk](https://github.com/meneerhenk))
- Export tool fixes [\#127](https://github.com/91divoc-ln/harrie-5/pull/127) ([renzenicolai](https://github.com/renzenicolai))
- put the additional properties on the ec\_decoded dictionary [\#125](https://github.com/91divoc-ln/harrie-5/pull/125) ([wasperen](https://github.com/wasperen))

## [v1.2.8](https://github.com/91divoc-ln/harrie-5/tree/v1.2.8) (2021-01-25)
[Full Changelog](https://github.com/91divoc-ln/harrie-5/compare/v1.2.7...v1.2.8)

**Closed issues:**

- properties added to Message are dropped along the way [\#121](https://github.com/91divoc-ln/harrie-5/issues/121)
- fails to encode BIG data [\#119](https://github.com/91divoc-ln/harrie-5/issues/119)
- no request data on message [\#117](https://github.com/91divoc-ln/harrie-5/issues/117)
- no validation of BSN for account\_requests [\#115](https://github.com/91divoc-ln/harrie-5/issues/115)
- decrypted data should be string not bytes [\#113](https://github.com/91divoc-ln/harrie-5/issues/113)
- BSN uitfilteren in accoun\_requests request\_data [\#109](https://github.com/91divoc-ln/harrie-5/issues/109)

**Merged pull requests:**

- More Conditional validate\_plugins for harrie5 [\#132](https://github.com/91divoc-ln/harrie-5/pull/132) ([helmo](https://github.com/helmo))
- Fix database connectors [\#131](https://github.com/91divoc-ln/harrie-5/pull/131) ([nicktencate](https://github.com/nicktencate))
- Sync bsn validate plugins with ansible repo [\#129](https://github.com/91divoc-ln/harrie-5/pull/129) ([helmo](https://github.com/helmo))
- Improved CSV export script [\#126](https://github.com/91divoc-ln/harrie-5/pull/126) ([renzenicolai](https://github.com/renzenicolai))
- Fix model: \_uuid -\> uuid and \_exception -\> exception  [\#124](https://github.com/91divoc-ln/harrie-5/pull/124) ([renzenicolai](https://github.com/renzenicolai))
- Update create\_csv.py so that it is functional again [\#123](https://github.com/91divoc-ln/harrie-5/pull/123) ([renzenicolai](https://github.com/renzenicolai))
- Remove certs prefix, make hsm settings configurable via template + json [\#120](https://github.com/91divoc-ln/harrie-5/pull/120) ([renzenicolai](https://github.com/renzenicolai))

## [v1.2.7](https://github.com/91divoc-ln/harrie-5/tree/v1.2.7) (2021-01-21)
[Full Changelog](https://github.com/91divoc-ln/harrie-5/compare/v1.2.6...v1.2.7)

**Merged pull requests:**

- getting the correct property from the message [\#118](https://github.com/91divoc-ln/harrie-5/pull/118) ([wasperen](https://github.com/wasperen))
- fix for \#115 [\#116](https://github.com/91divoc-ln/harrie-5/pull/116) ([wasperen](https://github.com/wasperen))

## [v1.2.6](https://github.com/91divoc-ln/harrie-5/tree/v1.2.6) (2021-01-21)
[Full Changelog](https://github.com/91divoc-ln/harrie-5/compare/1.2.6...v1.2.6)

## [1.2.6](https://github.com/91divoc-ln/harrie-5/tree/1.2.6) (2021-01-21)
[Full Changelog](https://github.com/91divoc-ln/harrie-5/compare/v1.2.5...1.2.6)

**Closed issues:**

- LINE 1: INSERT INTO account\_requests \(external\_id, digest, payload, ... [\#108](https://github.com/91divoc-ln/harrie-5/issues/108)

**Merged pull requests:**

- decrypt now returns a string rather than bytes, so we can create a json from it [\#114](https://github.com/91divoc-ln/harrie-5/pull/114) ([wasperen](https://github.com/wasperen))

## [v1.2.5](https://github.com/91divoc-ln/harrie-5/tree/v1.2.5) (2021-01-21)
[Full Changelog](https://github.com/91divoc-ln/harrie-5/compare/1.2.4...v1.2.5)

**Closed issues:**

- Geen created\_at in write.py [\#107](https://github.com/91divoc-ln/harrie-5/issues/107)

**Merged pull requests:**

- Mendel fixt eens iets [\#111](https://github.com/91divoc-ln/harrie-5/pull/111) ([meneerhenk](https://github.com/meneerhenk))

## [1.2.4](https://github.com/91divoc-ln/harrie-5/tree/1.2.4) (2021-01-21)
[Full Changelog](https://github.com/91divoc-ln/harrie-5/compare/v1.2.4...1.2.4)

## [v1.2.4](https://github.com/91divoc-ln/harrie-5/tree/v1.2.4) (2021-01-21)
[Full Changelog](https://github.com/91divoc-ln/harrie-5/compare/v1.2.3...v1.2.4)

**Merged pull requests:**

- Mendel's first fix [\#110](https://github.com/91divoc-ln/harrie-5/pull/110) ([meneerhenk](https://github.com/meneerhenk))

## [v1.2.3](https://github.com/91divoc-ln/harrie-5/tree/v1.2.3) (2021-01-20)
[Full Changelog](https://github.com/91divoc-ln/harrie-5/compare/v1.2.2...v1.2.3)

**Closed issues:**

- psycopg2.ProgrammingError: can't adapt type 'dict' [\#105](https://github.com/91divoc-ln/harrie-5/issues/105)

**Merged pull requests:**

- Convert dict using json, fixes \#105 [\#106](https://github.com/91divoc-ln/harrie-5/pull/106) ([Engelbarts](https://github.com/Engelbarts))

## [v1.2.2](https://github.com/91divoc-ln/harrie-5/tree/v1.2.2) (2021-01-20)
[Full Changelog](https://github.com/91divoc-ln/harrie-5/compare/v1.2.1...v1.2.2)

**Fixed bugs:**

- NoneType is not a dict \(big\_bsn\_translate\) [\#103](https://github.com/91divoc-ln/harrie-5/issues/103)

**Merged pull requests:**

- Initialize memoryTable, fixes \#103 [\#104](https://github.com/91divoc-ln/harrie-5/pull/104) ([Engelbarts](https://github.com/Engelbarts))

## [v1.2.1](https://github.com/91divoc-ln/harrie-5/tree/v1.2.1) (2021-01-20)
[Full Changelog](https://github.com/91divoc-ln/harrie-5/compare/v1.2.0...v1.2.1)

**Merged pull requests:**

- Room \#101 [\#102](https://github.com/91divoc-ln/harrie-5/pull/102) ([Engelbarts](https://github.com/Engelbarts))

## [v1.2.0](https://github.com/91divoc-ln/harrie-5/tree/v1.2.0) (2021-01-20)
[Full Changelog](https://github.com/91divoc-ln/harrie-5/compare/v1.0.10...v1.2.0)

**Merged pull requests:**

- run\*.sh [\#99](https://github.com/91divoc-ln/harrie-5/pull/99) ([annejan](https://github.com/annejan))

## [v1.0.10](https://github.com/91divoc-ln/harrie-5/tree/v1.0.10) (2021-01-20)
[Full Changelog](https://github.com/91divoc-ln/harrie-5/compare/v1.0.9...v1.0.10)

## [v1.0.9](https://github.com/91divoc-ln/harrie-5/tree/v1.0.9) (2021-01-20)
[Full Changelog](https://github.com/91divoc-ln/harrie-5/compare/v1.0.8...v1.0.9)

**Closed issues:**

- Reference to self.label instead of HSM.label [\#96](https://github.com/91divoc-ln/harrie-5/issues/96)

**Merged pull requests:**

- Use HSM.label, fixes \#96 [\#97](https://github.com/91divoc-ln/harrie-5/pull/97) ([Engelbarts](https://github.com/Engelbarts))

## [v1.0.8](https://github.com/91divoc-ln/harrie-5/tree/v1.0.8) (2021-01-20)
[Full Changelog](https://github.com/91divoc-ln/harrie-5/compare/v1.0.7...v1.0.8)

## [v1.0.7](https://github.com/91divoc-ln/harrie-5/tree/v1.0.7) (2021-01-20)
[Full Changelog](https://github.com/91divoc-ln/harrie-5/compare/v1.0.6...v1.0.7)

**Implemented enhancements:**

- Administrors module fails on lowercase loglevel [\#57](https://github.com/91divoc-ln/harrie-5/issues/57)
- Add BIG-request verify module [\#46](https://github.com/91divoc-ln/harrie-5/issues/46)

**Fixed bugs:**

- Possible circular import [\#81](https://github.com/91divoc-ln/harrie-5/issues/81)

**Closed issues:**

- Classmethod and property does not work in python 3.8.5 [\#86](https://github.com/91divoc-ln/harrie-5/issues/86)
- Vanuit de Vaccinatie-thread periodiek in metrics inserten dat de thread nog leeft, en geupdate heeft. [\#80](https://github.com/91divoc-ln/harrie-5/issues/80)
- SFTP naar AMP wanneer administrant QR en password krijgt . . [\#76](https://github.com/91divoc-ln/harrie-5/issues/76)
- Use the harrie5.conf jinja2 template [\#47](https://github.com/91divoc-ln/harrie-5/issues/47)
- toevoegen requests aan requirements.txt [\#27](https://github.com/91divoc-ln/harrie-5/issues/27)
- logger naar files / syslog [\#7](https://github.com/91divoc-ln/harrie-5/issues/7)

**Merged pull requests:**

- Feature/account request module [\#95](https://github.com/91divoc-ln/harrie-5/pull/95) ([Engelbarts](https://github.com/Engelbarts))
- Only source .env if it exists [\#94](https://github.com/91divoc-ln/harrie-5/pull/94) ([helmo](https://github.com/helmo))
- Fixed logging to syslog \#7 and heartbeat now tested [\#93](https://github.com/91divoc-ln/harrie-5/pull/93) ([Engelbarts](https://github.com/Engelbarts))
- Include the harrie5.conf.j2 for ansible in the package, \#ansible/51 [\#92](https://github.com/91divoc-ln/harrie-5/pull/92) ([helmo](https://github.com/helmo))
- Feature/account request module [\#91](https://github.com/91divoc-ln/harrie-5/pull/91) ([Engelbarts](https://github.com/Engelbarts))
- Feature/rename classes [\#89](https://github.com/91divoc-ln/harrie-5/pull/89) ([Engelbarts](https://github.com/Engelbarts))
- Feature/account request module [\#88](https://github.com/91divoc-ln/harrie-5/pull/88) ([Engelbarts](https://github.com/Engelbarts))
- Fixed Message class with new classproperty decorator, fixes \#86 [\#87](https://github.com/91divoc-ln/harrie-5/pull/87) ([Engelbarts](https://github.com/Engelbarts))
- Feature/46 big [\#85](https://github.com/91divoc-ln/harrie-5/pull/85) ([Engelbarts](https://github.com/Engelbarts))
- Feature/46 big [\#84](https://github.com/91divoc-ln/harrie-5/pull/84) ([wasperen](https://github.com/wasperen))
- Feature/49 kvk [\#83](https://github.com/91divoc-ln/harrie-5/pull/83) ([wasperen](https://github.com/wasperen))
- Engelbarts refactoring part 2 [\#82](https://github.com/91divoc-ln/harrie-5/pull/82) ([Engelbarts](https://github.com/Engelbarts))
- Update package.yml [\#72](https://github.com/91divoc-ln/harrie-5/pull/72) ([annejan](https://github.com/annejan))

## [v1.0.6](https://github.com/91divoc-ln/harrie-5/tree/v1.0.6) (2021-01-15)
[Full Changelog](https://github.com/91divoc-ln/harrie-5/compare/v1.0.4...v1.0.6)

## [v1.0.4](https://github.com/91divoc-ln/harrie-5/tree/v1.0.4) (2021-01-15)
[Full Changelog](https://github.com/91divoc-ln/harrie-5/compare/v1.0.3...v1.0.4)

**Implemented enhancements:**

- Refactor main [\#51](https://github.com/91divoc-ln/harrie-5/issues/51)

**Closed issues:**

- Unencrypted " [\#68](https://github.com/91divoc-ln/harrie-5/issues/68)
- Locatie van resources/cert naar certs [\#41](https://github.com/91divoc-ln/harrie-5/issues/41)
- Queuing [\#40](https://github.com/91divoc-ln/harrie-5/issues/40)
- mock BSN service [\#37](https://github.com/91divoc-ln/harrie-5/issues/37)

**Merged pull requests:**

- Engelbarts refactor main [\#77](https://github.com/91divoc-ln/harrie-5/pull/77) ([Engelbarts](https://github.com/Engelbarts))
- \[WIP\] Improve code with automatic QA [\#53](https://github.com/91divoc-ln/harrie-5/pull/53) ([stitch](https://github.com/stitch))
- Bsn mock [\#39](https://github.com/91divoc-ln/harrie-5/pull/39) ([wasperen](https://github.com/wasperen))

## [v1.0.3](https://github.com/91divoc-ln/harrie-5/tree/v1.0.3) (2021-01-12)
[Full Changelog](https://github.com/91divoc-ln/harrie-5/compare/v1.0.2...v1.0.3)

**Fixed bugs:**

- Unencrypted "type" fields [\#69](https://github.com/91divoc-ln/harrie-5/issues/69)

**Merged pull requests:**

- Check length of fields before decrypting, fixes \#69 [\#71](https://github.com/91divoc-ln/harrie-5/pull/71) ([Engelbarts](https://github.com/Engelbarts))
- Improve documentation on config [\#70](https://github.com/91divoc-ln/harrie-5/pull/70) ([stitch](https://github.com/stitch))

## [v1.0.2](https://github.com/91divoc-ln/harrie-5/tree/v1.0.2) (2021-01-11)
[Full Changelog](https://github.com/91divoc-ln/harrie-5/compare/v1.0.1...v1.0.2)

**Fixed bugs:**

- Fields received from input are not decoded when writing to DB [\#66](https://github.com/91divoc-ln/harrie-5/issues/66)
- Selection cirteria may be empty [\#64](https://github.com/91divoc-ln/harrie-5/issues/64)
- Exception in bsn\_transform [\#61](https://github.com/91divoc-ln/harrie-5/issues/61)

**Closed issues:**

- Field type in input needs to be transformed to type\_of\_registration [\#63](https://github.com/91divoc-ln/harrie-5/issues/63)
- Writer metrics are calculated after metrics have been written [\#59](https://github.com/91divoc-ln/harrie-5/issues/59)
- is 'dataclasses' missing from requirements.txt? [\#58](https://github.com/91divoc-ln/harrie-5/issues/58)
- Fix or 'accept' low-tier security issues [\#52](https://github.com/91divoc-ln/harrie-5/issues/52)

**Merged pull requests:**

- Engelbarts dev [\#67](https://github.com/91divoc-ln/harrie-5/pull/67) ([Engelbarts](https://github.com/Engelbarts))
- fix for mis-formatted or missing postal codes and date of births [\#65](https://github.com/91divoc-ln/harrie-5/pull/65) ([wasperen](https://github.com/wasperen))

## [v1.0.1](https://github.com/91divoc-ln/harrie-5/tree/v1.0.1) (2021-01-10)
[Full Changelog](https://github.com/91divoc-ln/harrie-5/compare/v1.0.0...v1.0.1)

**Merged pull requests:**

- Engelbarts dev [\#55](https://github.com/91divoc-ln/harrie-5/pull/55) ([Engelbarts](https://github.com/Engelbarts))

## [v1.0.0](https://github.com/91divoc-ln/harrie-5/tree/v1.0.0) (2021-01-10)
[Full Changelog](https://github.com/91divoc-ln/harrie-5/compare/v0.0.7...v1.0.0)

**Merged pull requests:**

- Engelbarts dev [\#43](https://github.com/91divoc-ln/harrie-5/pull/43) ([Engelbarts](https://github.com/Engelbarts))

## [v0.0.7](https://github.com/91divoc-ln/harrie-5/tree/v0.0.7) (2021-01-10)
[Full Changelog](https://github.com/91divoc-ln/harrie-5/compare/v0.0.6...v0.0.7)

## [v0.0.6](https://github.com/91divoc-ln/harrie-5/tree/v0.0.6) (2021-01-09)
[Full Changelog](https://github.com/91divoc-ln/harrie-5/compare/v0.0.5...v0.0.6)

## [v0.0.5](https://github.com/91divoc-ln/harrie-5/tree/v0.0.5) (2021-01-09)
[Full Changelog](https://github.com/91divoc-ln/harrie-5/compare/v0.0.4...v0.0.5)

## [v0.0.4](https://github.com/91divoc-ln/harrie-5/tree/v0.0.4) (2021-01-07)
[Full Changelog](https://github.com/91divoc-ln/harrie-5/compare/v0.0.3...v0.0.4)

**Closed issues:**

- BSN nummer verificatie [\#22](https://github.com/91divoc-ln/harrie-5/issues/22)
- queue limits [\#19](https://github.com/91divoc-ln/harrie-5/issues/19)
- KEY MAN key \(yubikey\) [\#18](https://github.com/91divoc-ln/harrie-5/issues/18)

**Merged pull requests:**

- fix field names and format of empty record and year of birth [\#38](https://github.com/91divoc-ln/harrie-5/pull/38) ([wasperen](https://github.com/wasperen))
- initial set-up of BSN service [\#30](https://github.com/91divoc-ln/harrie-5/pull/30) ([wasperen](https://github.com/wasperen))
- Tijmen [\#29](https://github.com/91divoc-ln/harrie-5/pull/29) ([TijmenBrink](https://github.com/TijmenBrink))

## [v0.0.3](https://github.com/91divoc-ln/harrie-5/tree/v0.0.3) (2021-01-05)
[Full Changelog](https://github.com/91divoc-ln/harrie-5/compare/v0.0.2...v0.0.3)

## [v0.0.2](https://github.com/91divoc-ln/harrie-5/tree/v0.0.2) (2021-01-05)
[Full Changelog](https://github.com/91divoc-ln/harrie-5/compare/0.0.1...v0.0.2)

**Merged pull requests:**

- add packaging script [\#35](https://github.com/91divoc-ln/harrie-5/pull/35) ([nicktencate](https://github.com/nicktencate))

## [0.0.1](https://github.com/91divoc-ln/harrie-5/tree/0.0.1) (2021-01-04)
**Closed issues:**

- administrator data [\#20](https://github.com/91divoc-ln/harrie-5/issues/20)
- Vaccinatie data [\#17](https://github.com/91divoc-ln/harrie-5/issues/17)
- Datamodel overwegingen [\#16](https://github.com/91divoc-ln/harrie-5/issues/16)
- private keys in environment variables [\#12](https://github.com/91divoc-ln/harrie-5/issues/12)
- Issues ophalen in omgekeerde volgorde [\#11](https://github.com/91divoc-ln/harrie-5/issues/11)
- validator per json veld laten werken. [\#9](https://github.com/91divoc-ln/harrie-5/issues/9)
- postgresql opslag support [\#8](https://github.com/91divoc-ln/harrie-5/issues/8)
- Getter om leren gaan met https en echte spullen ophalen. [\#6](https://github.com/91divoc-ln/harrie-5/issues/6)
- Testberichten via harrie-4 kunnen laden [\#4](https://github.com/91divoc-ln/harrie-5/issues/4)

**Merged pull requests:**

- Include smime [\#15](https://github.com/91divoc-ln/harrie-5/pull/15) ([Engelbarts](https://github.com/Engelbarts))
- Include smime [\#14](https://github.com/91divoc-ln/harrie-5/pull/14) ([Engelbarts](https://github.com/Engelbarts))
- Add files via upload [\#10](https://github.com/91divoc-ln/harrie-5/pull/10) ([meneerhenk](https://github.com/meneerhenk))
- Encrypt \(ter test\) met EC, decrypt specified fields [\#3](https://github.com/91divoc-ln/harrie-5/pull/3) ([meneerhenk](https://github.com/meneerhenk))
- RSA decrypt input works, including test run [\#2](https://github.com/91divoc-ln/harrie-5/pull/2) ([meneerhenk](https://github.com/meneerhenk))
- Create Architecture.md [\#1](https://github.com/91divoc-ln/harrie-5/pull/1) ([meneerhenk](https://github.com/meneerhenk))



\* *This Change Log was automatically generated by [github_changelog_generator](https://github.com/skywinder/Github-Changelog-Generator)*