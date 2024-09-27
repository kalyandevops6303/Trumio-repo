import json
import uuid
from typing import Any

from azure.servicebus import ServiceBusMessage
from fastapi import HTTPException, status

from app.server.config import config
from app.server.logger.custom_logger import logger
from app.server.vendor.client import servicebus_client

azure_bus_logger = logger.bind(vendor='Azure-Service-Bus')


async def send_event_to_bus(event_data: dict[str, Any], topic_name: str = config.AZURE_SERVICE_TOPIC):
    """
       Sends a Relevant Message based on Event Types to Service Bus Topic
    Args:
        event_data:
        **kwargs: Additional arguments that can be passed to BlobSasPermissions.

    Returns:
        str: The generated SAS token for the blob.
    """
    try:

        # Create a sender for the topic
        sender = servicebus_client.get_topic_sender(topic_name)

        # Create a message
        message = ServiceBusMessage(json.dumps(event_data))
        message.session_id = str(uuid.uuid4())
        # Send the message Sign up
        sender.send_messages(message)
        logger.debug(f'Event sent to Service Bus Topic: {topic_name} with data: {event_data}')
        # Close the sender and client

    except Exception as error:
        azure_bus_logger.exception(error)
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(error)) from error
    finally:
        if sender is not None or servicebus_client is not None:
            sender.close()
            servicebus_client.close()
