# elasticsearch archive to oss

> Required Elasticsearch/OpenSearch account permissions: see
> [Required Elasticsearch / OpenSearch permissions](README.md#required-elasticsearch--opensearch-permissions).
 
## build docker image

```shell
docker build -f Dockerfile.oss -t lqbing/esarchive:oss .
```

## Usage

run with `docker run`

```shell
docker run --rm -it -v /tmp/esarchive:/tmp --add-host <host name>:<ip address> lqbing/esarchive:oss --es-username <es-username> --es-password <es-password>  --es-host <es-host> --es-port 9200 

--oss-endpoint oss-cn-hongkong.aliyuncs.com --oss-bucket rnbbackup --oss-access-key-id <oss access key id> --oss-access-key-secret <oss access secret>  --regex=ks-* --start-date=2025-01-08 --end-date=2025-01-22 
```

or run in container background

```shell
docker run --rm -it --name esarchive --add-host <host name>:<ip address>  --entrypoint=ash lqbing/esarchive:oss
python /esarchive2oss.py --es-username <es-username> --es-password <es-password>  --es-host <es-host> --es-port 9200 --oss-endpoint oss-cn-hongkong.aliyuncs.com --oss-bucket rnbbackup --oss-access-key-id <oss access key id> --oss-access-key-secret <oss access secret>  --regex=ks-* --start-date=2025-01-08 --end-date=2025-01-22 
```