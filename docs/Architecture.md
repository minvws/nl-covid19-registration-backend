## Modules
communiceren per queue met size limit

elke module doet een specifieke actie

zet resultaten in de juiste queue (error, log, next process queue)

## Main runner
  start de modules
  schrijft statistieken over queue sizes en doet monitoring of alle threads draaien.
  als er een thread stuk is: restart met delay.

## Modules
* get (via https)
  haalt bestelling op
* RSA decrypt
 via PKCS#11 module
* EC decrypt
 via PKCS#11 module
* Validator
  Met plugins per veld
  Generic die velden checkt op combinaties
* Writer
  Schrijft naar de database op basis van sodium

  
## Notes
 PKCS#11 module mag slechts 1 sessie tegelijk hebben
 Daemon
 Logging via logging naar syslog
 
 
## Geen koppeling meer mogelijk -> wat doen we dan?

Elk bericht wat een queue doorgaat heeft een starttime en voor elke module een moduletime.
Zodat aan het einde van het bericht er een timing beschikbaar is zodat timing metrics mogelijk zijn.
Lekker database-loggen deze spullen.
