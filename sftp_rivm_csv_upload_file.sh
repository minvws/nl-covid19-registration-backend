#!/bin/sh

sftp -i /etc/brba/sftp-rivm-csv-ssh.key cimsbrba@sftp.cims.rivm.nl <<END
cd incoming
put $1
END
