# elasticsearch archive to blob

> Required Elasticsearch/OpenSearch account permissions: see
> [Required Elasticsearch / OpenSearch permissions](README.md#required-elasticsearch--opensearch-permissions).

## build docker image
```shell
docker build -f Dockerfile.blob -t lqbing/esarchive:blob .
```

## Usage

run with `docker run`

```shell
docker run --rm -it -v /tmp/esarchive:/tmp --add-host <host name>:<ip address> -e AZCOPY_SPA_APPLICATION_ID=<application id> -e AZCOPY_CLIENT_SECRET=<client secret> -e AZCOPY_TENANT_ID=<tenant id>  lqbing/esarchive:blob --es-username <es-username> --es-password <es-password>  --es-host <es-host> --es-port 9200 


```
or run in container background



## create storage account and container in azure portal

1. login to https://portal.azure.com/
2. Search for "Storage accounts"
3. Click on Storage accounts
4. Click on Create
5. Enter a name for your storage account (e.g., "logarchive")
6. Choose the subscription, resource group, and location that best suits your needs.
7. Select General purpose v2 as the account kind.
8. Choose the performance tier that best suits your needs.
9. Enable Blob public access if you want to allow anonymous access to your blobs.
10. Click Review + create
11. Click Create

## get auth token from azure portal

1. login to https://portal.azure.com/
2. Search for "Azure Active Directory"
3. Click on Azure Active Directory
4. Click on App registrations
5. Click on New registration
6. Enter a name for your app (e.g., "logarchive")
7. Choose the account type that best suits your needs.
8. Click Register
9. Copy the Application (client) ID and save it for later use.
10. Click on Certificates & secrets
11. Click on New client secret
12. Enter a description for your secret, choose an expiration time, and click Add
13. Copy the value of the new client secret and save it for later use.

## make sure the service principal has access to the blob

1. login to https://portal.azure.com/
2. Search for "Storage Accounts"
3. Click on Storage Accounts
4. click on your storage account (e.g., "rnblog")
5. Click on Access Control (IAM)
6. Click on Add
7. click on Add role assignment
8. Search for "Storage Blob Data Owner" and click on it
9. Click on Next
10. Click on Select members
11. Type in the service principal name you created earlier
12. Click on Service Principal Name: <your-service-principal-name>
13. Click on Select
14. Click on Review + assign
15. Click on Assign
