import json
import os
import uuid
from datetime import datetime, timezone

import boto3
from boto3.dynamodb.conditions import Key
from botocore.exceptions import ClientError

table = boto3.resource("dynamodb").Table(os.environ["TABLE_NAME"])

HEADERS = {"Content-Type": "application/json"}


def respond(status, body):
    return {"statusCode": status, "headers": HEADERS, "body": json.dumps(body)}


def lambda_handler(event, context):
    # The Cognito authorizer has already verified the token.
    # Its claims arrive here; "sub" is the user's unique ID.
    try:
        user_id = event["requestContext"]["authorizer"]["claims"]["sub"]
    except (KeyError, TypeError):
        return respond(401, {"message": "Unauthorized"})

    method = event["httpMethod"]
    item_id = (event.get("pathParameters") or {}).get("id")

    try:
        body = json.loads(event.get("body") or "{}")
    except json.JSONDecodeError:
        return respond(400, {"message": "Body must be valid JSON"})

    # GET /items - list the caller's items
    if method == "GET" and not item_id:
        result = table.query(KeyConditionExpression=Key("userId").eq(user_id))
        return respond(200, {"items": result["Items"]})

    # POST /items - create an item
    if method == "POST" and not item_id:
        title = str(body.get("title", "")).strip()
        if not title:
            return respond(400, {"message": "title is required"})
        item = {
            "userId": user_id,
            "itemId": str(uuid.uuid4()),
            "title": title[:200],
            "done": False,
            "createdAt": datetime.now(timezone.utc).isoformat(),
        }
        table.put_item(Item=item)
        return respond(201, item)

    # PUT /items/{id} - mark an item done or not done
    if method == "PUT" and item_id:
        try:
            result = table.update_item(
                Key={"userId": user_id, "itemId": item_id},
                UpdateExpression="SET #d = :d",
                ConditionExpression="attribute_exists(itemId)",
                ExpressionAttributeNames={"#d": "done"},
                ExpressionAttributeValues={":d": bool(body.get("done", False))},
                ReturnValues="ALL_NEW",
            )
        except ClientError as e:
            if e.response["Error"]["Code"] == "ConditionalCheckFailedException":
                return respond(404, {"message": "Item not found"})
            raise
        return respond(200, result["Attributes"])

    # DELETE /items/{id} - delete an item
    if method == "DELETE" and item_id:
        table.delete_item(Key={"userId": user_id, "itemId": item_id})
        return respond(200, {"deleted": item_id})

    return respond(400, {"message": "Unsupported request"})
