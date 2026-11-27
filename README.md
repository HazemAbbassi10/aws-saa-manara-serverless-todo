# Serverless To-Do API with Cognito Auth, DynamoDB and CloudFront

AWS Solutions Architect Associate graduation project (Project 3).

**Live demo:** [PASTE YOUR CLOUDFRONT URL, e.g. https://dxxxxxxxx.cloudfront.net](https://dxxxxxxxx.cloudfront.net)
**Demo login:** email `[DEMO EMAIL]` / password `[DEMO PASSWORD]` (throwaway test account)

## Architecture

![Architecture diagram](architecture.png)

## How it works

1. The user signs in against an **Amazon Cognito** user pool and receives an ID token (JWT).
2. The static page is served from a **private S3 bucket** through **CloudFront**, using origin access control, so the bucket is never public.
3. The page calls `/prod/*` on the same CloudFront domain. CloudFront forwards these calls to **API Gateway**, so there is one domain for the site and the API and no CORS setup is needed.
4. A **Cognito authorizer** on API Gateway validates the token. Requests without a valid token get `401`.
5. **Lambda** handles create, read, update and delete. It reads the user ID from the verified token and only touches that user's items.
6. **DynamoDB** stores the items, with partition key `userId` and sort key `itemId`.
7. **X-Ray** traces requests and **CloudWatch** collects Lambda logs.

## AWS services and why

| Service | Role | Why |
|---|---|---|
| Amazon Cognito | User sign-in and JWT tokens | Managed authentication, no password handling in my code |
| API Gateway (REST) | Public API with Cognito authorizer | Rejects unauthenticated requests before they reach Lambda |
| AWS Lambda (Python) | CRUD logic | No servers to manage, pay per request |
| Amazon DynamoDB (on-demand) | Item storage | No capacity planning, costs nothing when idle |
| Amazon S3 + CloudFront | Static frontend and global edge delivery | Private bucket, HTTPS, caching of the static page |
| AWS X-Ray | Distributed tracing | See the request path and latency |
| Amazon CloudWatch | Logs | Debugging and monitoring |

## Design decisions

- **Per-user data isolation:** the table key is the Cognito user ID (`sub` claim), so one user can never read another user's items.
- **Least-privilege IAM:** the Lambda role may only run `Query`, `PutItem`, `UpdateItem` and `DeleteItem` on this one table.
- **Single CloudFront domain for site and API:** removes CORS configuration and gives the API edge delivery.
- **CloudFront caching disabled for `/prod/*`:** API responses are user-specific and must not be shared between users.
- **Private S3 bucket with origin access control:** only CloudFront can read the site files.
- **Cost control:** every service is serverless and pay-per-use, so the project costs close to nothing when idle.

## Trade-offs and what I would add in production

- **AWS WAF:** [NOT DEPLOYED to stay within the free tier. In production I would put a web ACL on CloudFront with the Core, SQL database and Known bad inputs managed rule groups plus a rate-based rule.]
- **API Gateway response caching:** [NOT ENABLED: the cache is billed hourly and is not in the free tier. In production I would enable it for `GET /items`, with the Authorization header in the cache key.]
- **Custom domain:** the site uses the default `*.cloudfront.net` domain. In production I would use Route 53 and an ACM certificate.
- **Hosted sign-in:** the page calls the Cognito API directly with a username and password. In production I would use the Cognito hosted UI with the authorization code flow and add self sign-up.
- **X-Ray:** traces show API Gateway and Lambda. Subsegments for DynamoDB calls would need the `aws-xray-sdk` library packaged with the function.

## Screenshots

**API rejects requests without a token (401) and works with one**

![API test](screenshots/api-test.png)

**X-Ray trace map**

![Trace map](screenshots/trace-map.png)

[ADD MORE: the working web page, DynamoDB items, Cognito user pool, CloudFront distribution]

## Repository contents

- `index.html`: the frontend
- `lambda_function.py`: the Lambda handler
- `architecture.drawio` and `architecture.png`: the diagram

## Estimated cost

Within the AWS free tier at demo traffic. [ADD what the Billing page shows after a few days.]
