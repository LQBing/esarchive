import os
import subprocess
from typing import List
from urllib.parse import urljoin
from esarchive import ESArchive, parser
parser.description = "backup es data to blob"

parser.add_argument('--storage-account-name',
                    help='The name of the storage account.', required=True)
parser.add_argument('--container-name', help='The name of the container.',
                    default="esarchive")


class ESArchive2Blob(ESArchive):
    def __init__(self):
        super().__init__()
        self.storage_account_name = self.args.storage_account_name
        self.blob_full_backup_path = urljoin(
            f"https://{self.storage_account_name}.blob.core.windows.net/", self.args.backup_path)
        if not self.blob_full_backup_path.endswith("/"):
            self.blob_full_backup_path += "/"

    def __azcopy_ls(self, path: str) -> List[str]:
        azcopy_path = os.path.expanduser("/usr/bin/azcopy")
        proc = subprocess.run([azcopy_path] + ['--output-level', 'essential', "list", path],
                              capture_output=True)
        res = proc.stdout.decode('utf-8').split('\n')
        if self.debug:
            print(f"azcopy ls {path} : {res}")
        if proc.returncode != 0:
            raise RuntimeError(
                f"azcopy list failed for {path} (exit {proc.returncode}): "
                f"{proc.stderr.decode('utf-8', 'replace').strip()}")
        return [i.split(";")[0] for i in res]

    def __azcopy_cp(self, src: str, dst: str):
        azcopy_path = os.path.expanduser("/usr/bin/azcopy")
        if self.overwrite:
            cmd = [azcopy_path] + ["cp", "--overwrite", "true"] + [src, dst]
        else:
            cmd = [azcopy_path] + ["cp", "--overwrite", "false"] + [src, dst]
        proc = subprocess.run(cmd, capture_output=True)
        if self.debug:
            print(f"{cmd}")
            print(proc.stdout.decode('utf-8'))
            print(proc.stderr.decode('utf-8'))
        if proc.returncode != 0:
            raise RuntimeError(
                f"azcopy cp failed: {src} -> {dst} (exit {proc.returncode}): "
                f"{proc.stderr.decode('utf-8', 'replace').strip()}")

    def list_indices_in_backup(self):
        res = self.__azcopy_ls(self.blob_full_backup_path)
        if self.debug:
            print(f"list indices in backup : {res}")
        b_list = []
        for item in res:
            if not item:
                continue
            if not item.endswith(self.backup_extension):
                continue
            b_list.append(item.removeprefix(
                self.blob_full_backup_path).removesuffix(self.backup_extension).removeprefix("/").removesuffix(".json"))
        self.indices_in_backup = b_list
        return self.indices_in_backup

    def upload_indices(self) -> None:
        self.__azcopy_cp(self.workdir, self.blob_full_backup_path)

    def upload_index(self, index: str) -> None:
        print(f"uploading index {index}")
        if not self.dry_run:
            index_file_name = self._get_index_file_name(index)
            local_path = self._get_index_file_path(index)
            remote_path = urljoin(self.blob_full_backup_path, index_file_name)
            if not os.path.exists(local_path):
                raise Exception(
                    f"index backup file {local_path} does not exist")
            self.__azcopy_cp(local_path, remote_path)
        print(f"index {index} upload success")


if __name__ == "__main__":
    ea = ESArchive2Blob()
    ea.backup_indices()
