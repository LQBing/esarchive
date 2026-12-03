import os
import subprocess
from typing import List
from esarchive import ESArchive, parser, multi_urljoin

parser.description = "backup es data to oss"
parser.add_argument(
    '--oss-endpoint', help='The domain names that other services can use to access OSS', default="oss-cn-hangzhou.aliyuncs.com")
parser.add_argument(
    '--oss-bucket', help='The name of the bucket.', required=True)
parser.add_argument(
    '--oss-access-key-id', help='The AccessKey ID of your Alibaba Cloud account.', required=True)
parser.add_argument(
    '--oss-access-key-secret', help='The AccessKey Secret of your Alibaba Cloud account.', required=True)


class ESArchive2OSS(ESArchive):
    def __init__(self):
        super().__init__()
        self.oss_endpoint = self.args.oss_endpoint
        self.oss_bucket = self.args.oss_bucket
        self.oss_access_key_id = self.args.oss_access_key_id
        self.oss_access_key_secret = self.args.oss_access_key_secret
        self.oss_full_backup_path = "oss:" + \
            multi_urljoin(f"//{self.oss_bucket}", self.args.backup_path)
        self.create_ossutil_config()

    def create_ossutil_config(self):
        config_file_path = os.path.expanduser("~/.ossutilconfig")
        with open(config_file_path, "w") as f:
            f.write(
                f"[Credentials]\nendpoint={self.oss_endpoint}\naccessKeyID={self.oss_access_key_id}\naccessKeySecret={self.oss_access_key_secret}\n")

    def __ossutil(self, command):
        ossutil_path = os.path.expanduser("/usr/bin/ossutil64")
        res = subprocess.run([ossutil_path] + command.split(" "),
                             capture_output=True).stdout.decode('utf-8').split('\n')
        if self.debug:
            print(f"ossutil {command} : {res}")
        return res

    def __ossutil_ls(self, path: str) -> List[str]:
        ossutil_path = os.path.expanduser("/usr/bin/ossutil64")
        proc = subprocess.run([ossutil_path] + ["ls", "-s"] +
                              [path], capture_output=True)
        res = proc.stdout.decode('utf-8').split('\n')
        if self.debug:
            print(f"ossutil ls {path} : {res}")
        if proc.returncode != 0 and "Object Number is:" not in proc.stdout.decode('utf-8', 'replace'):
            raise RuntimeError(
                f"ossutil ls failed for {path} (exit {proc.returncode}): "
                f"{proc.stderr.decode('utf-8', 'replace').strip()}")
        if res[0].startswith("Error"):
            raise Exception(res[0])
        if len(res) < 4:
            raise Exception(res)
        if res[-4].startswith("Object Number is:"):
            return res[:-4]
        else:
            raise Exception(res)

    def __ossutil_cp(self, src: str, dst: str):
        ossutil_path = os.path.expanduser("/usr/bin/ossutil64")
        if self.overwrite:
            cmd = [ossutil_path] + ["cp", "-f"] + [src, dst]
        else:
            cmd = [ossutil_path] + ["cp", "-u"] + [src, dst]
        proc = subprocess.run(cmd, capture_output=True)
        if self.debug:
            print(f"{cmd}")
            print(proc.stdout.decode('utf-8'))
            print(proc.stderr.decode('utf-8'))
        if proc.returncode != 0:
            raise RuntimeError(
                f"ossutil cp failed: {src} -> {dst} (exit {proc.returncode}): "
                f"{proc.stderr.decode('utf-8', 'replace').strip()}")

    def list_indices_in_backup(self) -> List[str]:
        res = self.__ossutil_ls(self.oss_full_backup_path)
        b_list = []
        for item in res:
            if not item.startswith(self.oss_full_backup_path):
                raise Exception("Error in list indices in backup")
            if not item.endswith(self.backup_extension):
                continue
            b_list.append(item.removeprefix(
                self.oss_full_backup_path).removesuffix(self.backup_extension).removeprefix("/").removesuffix(".json"))
        self.indices_in_backup = b_list
        return self.indices_in_backup

    def upload_indices(self) -> None:
        self.__ossutil_cp(self.workdir, self.oss_full_backup_path)

    def upload_index(self, index: str) -> None:
        print(f"uploading index {index}")
        if not self.dry_run:
            index_file_name = self._get_index_file_name(index)
            local_path = self._get_index_file_path(index)
            remote_path = "oss:" + \
                multi_urljoin(f"//{self.oss_bucket}",
                              self.args.backup_path, index_file_name)
            if not os.path.exists(local_path):
                print(f"index backup file {local_path} does not exist")
                return
            self.__ossutil_cp(local_path, remote_path)
        print(f"index {index} upload success")


if __name__ == "__main__":
    ea = ESArchive2OSS()
    ea.backup_indices()
