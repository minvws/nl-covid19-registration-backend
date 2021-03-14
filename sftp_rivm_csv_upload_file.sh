#!/bin/sh

sftp -i /etc/brba/sftp-rivm-csv-ssh-prod.crt cimsbrba@sftp.cims.rivm.nl <<END
cd incoming
put $1
END
