from fastapi import APIRouter, Body, Depends
from fastapi.responses import ORJSONResponse

import app.server.vendor.fcm as model_service
from app.server.models.fcm import SubscribeTopic, UnSubscribeTopic
from app.server.static import enums
from app.server.utils.token_util import JWTAuthUser

fcm_router = APIRouter()


@fcm_router.post('/user/subscribe', summary='Subscribe to a topic. Called when user logs in', deprecated=True)
async def subscribe(params: SubscribeTopic = Body(...), token=Depends(JWTAuthUser([enums.Role.CLIENT, enums.Role.TALENT]))) -> ORJSONResponse:
    """
    Subscribes a registration token to an FCM topic. Also it Unsubscribes a
    registration token from an FCM topic if old_token is provided.

    ### Args:
    - **params**: An object containing the topic, token, and old_token parameters.
    ### Returns:
    - An object containing the returned data and a "SUCCESS" status message.
    """
    topic = 'u' + token['user_id']
    data = await model_service.subscribe_topic(topic, params.token, params.old_token)

    return {'status': 'SUCCESS', 'data': data}


@fcm_router.post('/user/unsubscribe', summary='UnSubscribe from a topic. Called when user logs out', deprecated=True)
async def unsubscribe(params: UnSubscribeTopic = Body(...), token=Depends(JWTAuthUser([enums.Role.CLIENT, enums.Role.TALENT]))) -> ORJSONResponse:
    """
    Unsubscribes a registration token from an FCM topic.

    ### Args:
    - **params**: Instance of `UnSubscribeTopic` with the `topic` and `token` values.
    ### Returns:
    - A JSON response with `status` and `data` keys.
    """

    topic = 'u' + token['user_id']
    data = await model_service.unsubscribe_topic(topic, params.token)

    return {'status': 'SUCCESS', 'data': data}
