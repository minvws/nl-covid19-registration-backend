## Trouble shooting


### Vaccinaties afgekeurd door tijdelijke storing

- Noteer de external id's uit de log.
- Zorg dat de storing is opgelost.
- Login in op de frontend_db vanaf h4
- Query:

```
begin;
update vaccinations set synchronised=false, synchronised_at=null where id='xxxxx-xxxx-xxx-xxxx-xxx';
commit;
```

- Kijk in de harrie5-vaccinations log of ze nu wel goed verwerkt worden.
- of check met `check.sh --external xxxxx-xxxx-xxx-xxxx-xxx`
