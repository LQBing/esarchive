import os
import re
import json
import shutil
import base64
import argparse
import subprocess
import urllib.request
from typing import List
from datetime import datetime
from urllib.parse import urljoin, quote_plus


parser = argparse.ArgumentParser(description="backup es data")
parser.add_argument(
    '--es-protocol', help='The protocol of elasticsearch.', default="https")
parser.add_argument(
    '--es-host', help='The host of elasticsearch.', default="localhost")
parser.add_argument(
    '--es-port', help='The port of elasticsearch.', default=9200)
parser.add_argument(
    '--es-username', help='The username of elasticsearch.', required=True)
parser.add_argument(
    '--es-password', help='The password of elasticsearch.', required=True)
parser.add_argument(
    '--debug', help='debug mode, default is False', action='store_true')
parser.add_argument(
    '--dry-run', help='The dry run of esarchive.', action='store_true')
parser.add_argument(
    '--workdir', help='The work directory of esarchive.', default='/tmp/esarchive')
parser.add_argument(
    '--not-compress', help='Do not compress the data.', action='store_true')
parser.add_argument('--indices', help='The indices of esarchive.', default=[])
parser.add_argument('--regex', help='The regex of indices.', default=".*")
parser.add_argument(
    '--start-date', help='The start date of indices.', default=None)
parser.add_argument(
    '--end-date', help='The end date of indices.', default=None)
parser.add_argument(
    '--overwrite', help='Whether to overwrite existing backup files.', action='store_true')
parser.add_argument('--backup-today-index',
                    help='Backup today index. Backup will skip today index if this option is not set.', action='store_true')
parser.add_argument('--not-clean-local-index-immediately',
                    help='Keep local index file. By default, local index file will be deleted after upload to storage immediately.', action='store_true')
parser.add_argument(
    '--backup-path', help='The backup path of esarchive.', default='esarchive')


def filter_indeices_list(original_list: List[str]) -> List[str]:
    return list(filter(
        lambda x: re.search(r'-\d{4}\.\d{2}\.\d{2}$', x),
        original_list
    ))


def multi_urljoin(*parts):
    return urljoin(parts[0], "/".join(quote_plus(part.strip("/"), safe="/") for part in parts[1:]))


class ESArchive:
    def __init__(self):
        self.backup_extension = '.gz'
        self.args = parser.parse_args()
        self.es_protocol = self.args.es_protocol
        self.es_host = self.args.es_host
        self.es_port = self.args.es_port
        self.es_username = self.args.es_username
        self.es_password = self.args.es_password
        self.debug = self.args.debug
        self.dry_run = self.args.dry_run
        self.overwrite = self.args.overwrite
        self.workdir = self.args.workdir
        self.not_compress = self.args.not_compress
        self.indices = self.args.indices
        self.regex = self.args.regex
        self.start_date = self.args.start_date
        self.end_date = self.args.end_date
        self.indices_in_es = []
        self.indices_in_backup = []
        self.backup_today_index = self.args.backup_today_index
        self.not_clean_local_index_immediately = self.args.not_clean_local_index_immediately

    def clean_workdir(self):
        for filename in os.listdir(self.workdir):
            file_path = os.path.join(self.workdir, filename)
            try:
                if os.path.isfile(file_path) or os.path.islink(file_path):
                    os.unlink(file_path)
                elif os.path.isdir(file_path):
                    shutil.rmtree(file_path)
            except Exception as e:
                print('Failed to delete %s. Reason: %s' % (file_path, e))

    def __get_es_request(self, url):
        url = f"{self.es_protocol}://{self.es_host}:{self.es_port}/{url}"
        if self.debug:
            print(f"GET es request {url}")
        headers = {
            "Authorization": f"Basic {base64.b64encode(f'{self.es_username}:{self.es_password}'.encode()).decode()}"
        }
        req = urllib.request.Request(url, headers=headers)
        response = urllib.request.urlopen(req)
        if response.getcode() == 200:
            return response.read().decode('utf-8')
        else:
            raise Exception("Failed to get data from ES")

    def __get_es_request_as_json(self, url):
        return json.loads(self.__get_es_request(url))

    def list_indices_in_es(self):
        res = self.__get_es_request_as_json("_cat/indices?v&format=json")
        self.indices_in_es = [index['index'] for index in res]
        if self.debug:
            print(f"indices in ES: {self.indices_in_es}")
        return filter_indeices_list(self.indices_in_es)

    def list_indices_in_backup(self):
        # Inheritance Implementation
        pass

    def _get_index_file_name(self, index):
        if self.not_compress:
            return f"{index}.json"
        else:
            return f"{index}.json{self.backup_extension}"

    def _get_index_file_path(self, index):
        return os.path.join(self.workdir, self._get_index_file_name(index))

    def pull_index(self, index_name):
        print(f"Pulling index {index_name}...")
        elasticdump_path = os.path.expanduser("/usr/local/bin/elasticdump")
        if not self.dry_run:
            index_file = self._get_index_file_name(index_name)
            if self.not_compress:
                command = f"--quiet --type=data --input={self.es_protocol}://{self.es_username}:{self.es_password}@{self.es_host}:{self.es_port}/{index_name} --output={self.workdir}/{index_file}"
            else:
                command = f"--quiet --type=data --input={self.es_protocol}://{self.es_username}:{self.es_password}@{self.es_host}:{self.es_port}/{index_name} --output={self.workdir}/{index_file} --fsCompress"

            proc = subprocess.run([elasticdump_path] + command.split(" "),
                                  capture_output=True)
            if self.debug:
                print(command)
                print(proc.stdout.decode('utf-8'))
                print(proc.stderr.decode('utf-8'))
            if proc.returncode != 0:
                # elasticdump writes an output file even on failure; drop it so
                # a bad dump is never uploaded, and fail loudly.
                self.clean_index(index_name)
                raise RuntimeError(
                    f"elasticdump failed for index {index_name} "
                    f"(exit {proc.returncode}): "
                    f"{proc.stderr.decode('utf-8', 'replace').strip()}")
        print(f"Index {index_name} pulled.")

    def pull_all_indices(self):
        for index in self.indices_in_es:
            self.pull_index(index)

    def upload_index(self) -> None:
        # Inheritance Implementation
        pass

    def clean_index(self, index_name: str) -> None:
        file_path = self._get_index_file_path(index_name)
        if os.path.exists(file_path):
            os.remove(file_path)

    def backup_all_indices(self):
        self.clean_workdir()
        for index in self.indices_in_es:
            self.pull_index(index)
            self.upload_index(index)
            if not self.not_clean_local_index_immediately:
                self.clean_index(index)

    def backup_indices(self) -> None:
        self.clean_workdir()
        self.list_indices_in_backup()
        indices = []
        if self.indices:
            indices = self.indices
        else:
            indices = self.list_indices_in_es()
        if self.regex:
            if self.debug:
                print(f"regex: {self.regex}")
            indices = [index for index in indices if re.match(
                self.regex, index)]
            if self.debug:
                print(f"indices filtered by regex : {indices}")
        if not self.backup_today_index:
            today_index_suffix = datetime.now().strftime('%Y.%m.%d')
            indices = [
                index for index in indices if not index.endswith(today_index_suffix)]
        start_date = None
        end_date = None
        if self.start_date:
            start_date = datetime.strptime(self.start_date, "%Y-%m-%d")
        if self.end_date:
            end_date = datetime.strptime(self.end_date, "%Y-%m-%d")
        for index in indices:
            index_date = datetime.strptime(
                index.split("-")[-1], "%Y.%m.%d")
            if not start_date and not end_date:
                if not self.overwrite and index in self.indices_in_backup:
                    print(f"index {index} already exists in backup")
                    continue
                self.pull_index(index)
                self.upload_index(index)
                if not self.not_clean_local_index_immediately:
                    self.clean_index(index)
            elif start_date and not end_date:
                if index_date >= start_date:
                    if not self.overwrite and index in self.indices_in_backup:
                        print(f"index {index} already exists in backup")
                        continue
                    self.pull_index(index)
                    self.upload_index(index)
                    if not self.not_clean_local_index_immediately:
                        self.clean_index(index)
            elif not start_date and end_date:
                if index_date <= end_date:
                    if not self.overwrite and index in self.indices_in_backup:
                        print(f"index {index} already exists in backup")
                        continue
                    self.pull_index(index)
                    self.upload_index(index)
                    if not self.not_clean_local_index_immediately:
                        self.clean_index(index)
            else:
                if start_date <= index_date <= end_date:
                    if not self.overwrite and index in self.indices_in_backup:
                        print(f"index {index} already exists in backup")
                        continue
                    self.pull_index(index)
                    self.upload_index(index)
                    if not self.not_clean_local_index_immediately:
                        self.clean_index(index)
