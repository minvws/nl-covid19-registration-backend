from typing import Union
import queue
import io
import csv
from datetime import datetime
from subprocess import PIPE, Popen  # nosec
from app.harrie5.model import Message
from app.harrie5.modules.thread import HarrieThread

class CsvWriter(HarrieThread):
    def __init__(self, _in_cls: Message, out_cls: Message, in_queue: Union[queue.Queue, None], # pylint: disable=too-many-arguments,line-too-long
                 csv_queue: Union[queue.Queue, None] = None, dpv210: bool = False,
                 exported_at = datetime.now().replace(tzinfo=datetime.now().astimezone().tzinfo)):
        super().__init__(in_queue=in_queue)
        self.dpv210 = dpv210
        self.exported_at = exported_at
        self.csv_file = io.StringIO()
        self.csv_writer = csv.writer(self.csv_file, delimiter=';')
        self.exported_ids = []
        self.out_cls = out_cls
        self.csv_queue = csv_queue
        self.start()

    def process(self, message: Message):
        self.csv_writer.writerow(message.csv_row(self.dpv210))
        self.exported_ids.append(message.id)
        #message.debug()

    def stop(self):
        if self.dpv210:
            output = "Header;CIMS210-1.0;B0001;{};{}\n".format(self.exported_at.strftime("%Y%m%d%H%M"), len(self.exported_ids))
        else:
            output = "Header;CIMS-1.0;B0001;{};{}\n".format(self.exported_at.strftime("%Y%m%d%H%M"), len(self.exported_ids))
        self.csv_file.seek(0)
        for csv_row in self.csv_file:
            output += "{}\n".format(csv_row.strip())
        message = self.out_cls(output, self.exported_ids)
        self.csv_queue.put(message)
        self.csv_queue.put("stop")

class FileWriter(HarrieThread):
    def __init__(self, _cls: Message, in_queue: Union[queue.Queue, None], out_queue: Union[queue.Queue, None], file_name: str):
        super().__init__(in_queue=in_queue, out_queue=out_queue)
        self.file_name = file_name
        self.file_handle = open(self.file_name, "w")
        self.start()

    def process(self, message: Message):
        self.file_handle.write(message.payload)

    def stop(self):
        self.file_handle.close()

class Encrypt(HarrieThread):
    def __init__(self, _cls: Message, in_queue: Union[queue.Queue, None],
                 out_queue: Union[queue.Queue, None], certificate_file_name: str):
        super().__init__(in_queue=in_queue, out_queue=out_queue)
        self.certificate_file_name = certificate_file_name
        self.start()

    def process(self, message: Message):
        unencrypted_data = message.payload
        openssl_process = Popen(
            ['openssl', 'cms', '-encrypt', '-aes-256-cbc', '-outform', 'pem', self.certificate_file_name],
            stdout=PIPE,
            stdin=PIPE,
            stderr=PIPE,
        )
        openssl_process.communicate(input=unencrypted_data.encode('utf-8'))
        openssl_process.stdin.close()  # End of input
        openssl_process.wait()  # Wait for process to end
        output = openssl_process.communicate()  # Read encrypted data from stdout of the openssl process
        errorcode = output[1].decode('utf-8')
        if len(errorcode) > 0:
            raise Exception("OpenSSL returned an error", errorcode)
        if openssl_process.returncode != 0:
            raise Exception("OpenSSL returned a non zero return code", openssl_process.returncode)
        encrypted_data = output[0].decode('utf-8')
        message.payload = encrypted_data
