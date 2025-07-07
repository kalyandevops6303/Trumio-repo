# pylint: skip-file
from datetime import timedelta
from typing import Any, Optional

from fastapi import HTTPException, status

import app.server.database.core_data as core_service
import app.server.services.comet_chat as comet_chat_service
from app.server.models.assessment import AssessmentUpdateRequest
from app.server.models.file_upload import Document
from app.server.models.flextern_addition_info import TalentsAdditionInfoCreateDB, TalentsUpdateAdditionInfoDB
from app.server.models.talent_info import FlexternInfoUpdateRequest, FlexternTalentInfoDB, TalentInfoCreateDB, TalentInfoCreateRequest, TalentInfoUpdateDB, TalentInfoUpdateRequest
from app.server.models.users import EmailVerifyRequest, UserReportDB, UserReportRequest, UserUpdateDB
from app.server.models.users_availability import FlexternsAvailabilityCreateDB, FlexternsAvailabilityUpdateDB, UsersAvailabilityCreateDB, UsersAvailabilityUpdateDB
from app.server.services import file_upload as file_service
from app.server.services import legal, validations, validators_helper
from app.server.services.legal_client import LegalClient
from app.server.static import aggregate, constants, enums, localization
from app.server.static.collections import Collections
from app.server.utils import date_utils
from app.server.vendor import storage


async def create_talent_account(params: TalentInfoCreateRequest, token: dict[str, Any]) -> dict[str, Any]:
    """
    Create a talent account with the given parameters and authentication token.

    Args:
        params (TalentInfoCreateRequest): The parameters for creating the talent account.
        token (dict[str, Any]): The authentication token.

    Returns:
        dict[str, Any]: A dictionary containing the success message and the Comet Chat token,
                        if the talent account was created successfully. Otherwise, a dictionary
                        containing the success message without the Comet Chat token.
    """
    # Get the user_id from the token
    user_id = token['user_id']

    # Convert the params object to a dictionary, excluding None values
    input_data = params.model_dump(exclude_none=True)

    # Check if talent info already exists for the user
    talent = await core_service.read_one(Collections.TALENT_INFO, data_filter={'user_id': user_id})

    if params.first_name and params.last_name:
        # Create a UserUpdateDB object with PROFILE_DETAILS checkpoint
        user_update = UserUpdateDB(checkpoint=enums.Checkpoint.PROFILE_DETAILS).model_dump(exclude_none=True)

    # If image_uri is provided, verify the blob and generate a download URL
    if params.image_uri:
        await storage.verify_blob(params.image_uri, ['image/jpg', 'image/jpeg', 'image/png', 'multipart/form-data'], False)
        image_uri = await storage.generate_download_url(params.image_uri, False)
        input_data['image_uri'] = image_uri
        # input_data['image_uri'] = image_uri.replace(config.BLOB_BASE_URI, config.REDIRECTION_BLOB_BASE_URI)

    # If talent info already exists, create a TalentInfoUpdateDB object
    # Otherwise, create a TalentInfoCreateDB object and set is_update to True
    if talent:
        if input_data.get('resume'):
            resume = await file_service.verify_project_files([Document(**input_data['resume'])])
            input_data['resume'] = resume[-1]
        talent_to_create = TalentInfoUpdateDB(**input_data).model_dump(exclude_none=True)
    else:
        input_data['user_id'] = user_id
    if await validations.verify_flextern_talent_by_email(user_email=user_id):
        input_data['user_id'] = user_id
        flexterns = await core_service.read_one(Collections.FLEXTERN_INVITATION, data_filter={'invitee.user_id': user_id})
        input_data['org_slug_id'] = flexterns['org_slug_id']
        if talent:
            talent_to_create = FlexternTalentInfoDB(**input_data).model_dump(exclude_none=True, exclude_defaults=True)
        else:
            talent_to_create = FlexternTalentInfoDB(**input_data).model_dump()
    else:
        input_data['user_id'] = user_id
        talent_to_create = TalentInfoCreateDB(**input_data).model_dump()

    if 'image_uri' not in talent_to_create and 'image_uri' in input_data:
        talent_to_create['image_uri'] = input_data['image_uri']
    # Start a transaction and update talent info in the database
    async with await core_service.get_session() as session:
        async with session.start_transaction():
            await core_service.update_one(Collections.TALENT_INFO, data_filter={'user_id': user_id}, update={'$set': talent_to_create}, upsert=True, session=session)
            if params.first_name and params.last_name:
                await core_service.update_one(Collections.USERS, user_id, update={'$set': user_update}, session=session)

    # Create a user in Comet Chat and get the auth token
    chat_response = await comet_chat_service.create_user(token)

    # If no error in creating user, return success message with Comet Chat token
    if not chat_response.get('error'):
        comet_chat_token = chat_response['data']['authToken']
        return {'message': 'Talent account created successfully', 'comet_chat_token': comet_chat_token}

    # If error in creating user, return success message without Comet Chat token
    return {'message': 'Talent account created successfully'}


async def verify_institute_email_otp_handler(request: EmailVerifyRequest, user_id: str):
    """
    Verifies the email OTP and creates a new user in the database.

    Args:
        request: An instance of EmailVerifyRequest containing email and code.
        user_agent: A dictionary containing user agent information.
    Returns:
        A dictionary containing tokens and checkpoint.
    Raises:
        HTTPException: If email already exists, OTP does not exist, OTP is invalid, or OTP is expired.
    """

    # Email should not already exist.
    existing_user = await core_service.read_one(Collections.USERS, data_filter={'email': request.email, 'is_deleted': False, 'checkpoint': {'$ne': 'COMPLETE'}})

    if existing_user:
        raise HTTPException(status.HTTP_409_CONFLICT, localization.EXCEPTION_EMAIL_EXISTS)

    # Check if the OTP is valid.
    existing_otp = await core_service.read_one(Collections.EMAIL_OTP_COLLECTION, data_filter={'email': request.email, 'user_type': request.user_type, 'is_used': False})
    if not existing_otp:
        raise HTTPException(status.HTTP_404_NOT_FOUND, localization.EXCEPTION_OTP_NOT_EXIST)
    if existing_otp['is_used']:
        return HTTPException(status.HTTP_400_BAD_REQUEST, localization.EXCEPTION_OTP_INVALID)
    if request.code != existing_otp['code']:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, localization.EXCEPTION_OTP_INVALID)

    # Invalidate the current OTP.
    existing_otp['is_used'] = True
    await core_service.update_one(Collections.EMAIL_OTP_COLLECTION, existing_otp['_id'], update={'$set': existing_otp})
    if date_utils.has_expired(existing_otp['expiry']):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, localization.EXCEPTION_OTP_EXPIRED)

    await core_service.update_one(Collections.ADDITIONAL_INFO, data_filter={'user_id': user_id}, update={'$set': {'educational_institute.institute_email_verify': True}})

    return {'status': 'Successfully validated the OTP'}

    # pylint: disable=too-many-branches, too-many-statements


async def update_talent_profile_details(params: TalentInfoUpdateRequest, token: dict[str, Any]) -> dict[str, Any]:
    # pylint: disable=too-many-locals
    """
    Update the talent profile details.

    Args:
        params (TalentInfoUpdateRequest): The request parameters.
        token (dict): The user token.

    Returns:
        dict: A dictionary with a success message.

    Raises:
        HTTPException: If the talent does not exist or if the availability data is invalid.
    """
    # pylint: disable=too-many-boolean-expressions
    # Extract relevant data from the request parameters
    input_data = params.model_dump(exclude_none=True)
    user_id = token['user_id']

    # Check if talent profile exists
    talent_exists = await core_service.read_one(Collections.TALENT_INFO, data_filter={'user_id': user_id, 'is_deleted': False})
    if not talent_exists:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_TALENT_NOT_FOUND)

    # Validate the model metadata
    await validators_helper.validate_model_metadata(params_dict=input_data)
    if 'image_uri' in params:
        input_data['image_uri'] = params.image_uri

    # Process the image URI, if present
    if params.image_uri:
        await storage.verify_blob(params.image_uri, ['image/jpg', 'image/jpeg', 'image/png', 'multipart/form-data'], False)
        image_uri = await storage.generate_download_url(params.image_uri, False)
        input_data['image_uri'] = image_uri
        # input_data['image_uri'] = image_uri.replace(config.BLOB_BASE_URI, config.REDIRECTION_BLOB_BASE_URI)
    # Adding additional info for flexterns
    change_additional_info = False
    if await validations.verify_flextern_talent_by_email(user_email=user_id):
        if params.additional_info:
            change_additional_info = True
            additional_info_exists = await core_service.read_one(Collections.ADDITIONAL_INFO, data_filter={'user_id': user_id, 'is_deleted': False})
            if additional_info_exists:
                additional_info_data = TalentsUpdateAdditionInfoDB(**input_data['additional_info']).model_dump(exclude_none=True)
            else:
                additional_info_data = TalentsAdditionInfoCreateDB(user_id=token['user_id'], **input_data['additional_info']).model_dump(exclude_none=True)
            del input_data['additional_info']

    # Process the availability data, if present
    change_availability = False
    if params.availability:
        if not params.availability.weekdays_avl and not params.availability.weekends_avl:
            if await validations.verify_flextern_talent_by_email(user_email=user_id) is False or await validations.verify_flextern_client_by_email(user_email=user_id) is False:
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=localization.EXCEPTION_INVALID_AVAILABILITY_DATA)
        change_availability = True
        availability_exists = await core_service.read_one(Collections.USER_AVAILABILITY, data_filter={'user_id': user_id, 'is_deleted': False})
        if availability_exists:
            availability_data = UsersAvailabilityUpdateDB(**input_data['availability']).model_dump(exclude_none=True)
        else:
            availability_data = UsersAvailabilityCreateDB(user_id=user_id, **input_data['availability']).model_dump(exclude_none=True)
        del input_data['availability']

    if input_data.get('resume'):
        resume = await file_service.verify_project_files([Document(**input_data['resume'])])
        input_data['resume'] = resume[-1]

    if input_data.get('identity_verification'):
        identity_verification = await file_service.verify_project_files([Document(**input_data['identity_verification'])])
        input_data['identity_verification'] = identity_verification[-1]

    # pylint: disable=too-many-nested-blocks
    # Update the expertise data for recommendation
    if params.expertise:
        expertises = params.expertise.skills
        if params.expertise.tools:
            expertises.extend(params.expertise.tools)
        data_filter = {'is_deleted': False, 'user_id': user_id}
        user_exists = await core_service.read_one(Collections.ASSESSED_CANDIDATES, data_filter=data_filter)  # checking whether user exists
        if user_exists:
            for test in user_exists['assessments']:
                if 'hidden' in test:
                    if test['hidden'] is False:
                        if 'expertise_id' in test:
                            expertises.append(test['expertise_id'])
            updated_recommendation = AssessmentUpdateRequest(recommendation_id=set(expertises)).model_dump(exclude_none=True)  # have to update the existing master list
            await core_service.update_one(Collections.ASSESSED_CANDIDATES, data_filter={'user_id': user_id}, update={'$set': updated_recommendation})

    # Update the expertise data for recommendation
    if params.expertise:
        if params.expertise.skills:
            expertises = params.expertise.skills
        if params.expertise.tools:
            expertises.extend(params.expertise.tools)
        data_filter = {'is_deleted': False, 'user_id': user_id}
        user_exists = await core_service.read_one(Collections.ASSESSED_CANDIDATES, data_filter=data_filter)  # checking whether user exists
        if user_exists:
            reccs = user_exists['recommendation_id']
            reccs.extend(expertises)
            updated_recommendation = AssessmentUpdateRequest(recommendation_id=set(reccs)).model_dump(exclude_none=True)  # have to update the existing master list
            await core_service.update_one(Collections.ASSESSED_CANDIDATES, data_filter={'user_id': user_id}, update={'$set': updated_recommendation})

    # Prepare the talent update data
    if await validations.verify_flextern_talent(user_data=user_exists):
        talent_update = FlexternTalentInfoDB(**input_data).model_dump(exclude_none=True, exclude_defaults=True)
    else:
        talent_update = TalentInfoUpdateDB(**input_data).model_dump(exclude_none=True)

    # Update the talent info and availability in the database transactionally
    async with await core_service.get_session() as session:
        async with session.start_transaction():
            updated_talent = await core_service.update_one(Collections.TALENT_INFO, talent_exists['_id'], update={'$set': talent_update}, session=session)
            if change_availability:
                await core_service.update_one(Collections.USER_AVAILABILITY, data_filter={'user_id': user_id, 'is_deleted': False}, update={'$set': availability_data}, session=session, upsert=True)
            if change_additional_info:
                await core_service.update_one(Collections.ADDITIONAL_INFO, data_filter={'user_id': user_id, 'is_deleted': False}, update={'$set': additional_info_data}, session=session, upsert=True)

    # Update the talent in the external chat service, if necessary
    if params.first_name or params.last_name or params.image_uri or params.availability or params.role or params.tagline:
        await comet_chat_service.update_user(updated_talent, token)

    # Return success message
    return {'message': 'Talent Updated Successfully'}

    # pylint: disable=too-many-locals, too-many-nested-blocks


async def update_flextern_profile_details(params: FlexternInfoUpdateRequest, token: dict[str, Any]) -> dict[str, Any]:
    """
    Update the talent profile details.

    Args:
        params (TalentInfoUpdateRequest): The request parameters.
        token (dict): The user token.

    Returns:
        dict: A dictionary with a success message.

    Raises:
        HTTPException: If the talent does not exist or if the availability data is invalid.
    """
    # pylint: disable=too-many-boolean-expressions
    # Extract relevant data from the request parameters
    input_data = params.model_dump(exclude_none=True)
    user_id = token['user_id']

    # Check if talent profile exists
    talent_exists = await core_service.read_one(Collections.TALENT_INFO, data_filter={'user_id': user_id, 'is_deleted': False})
    if not talent_exists:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_TALENT_NOT_FOUND)

    # Validate the model metadata
    await validators_helper.validate_model_metadata_flextern(params_dict=input_data)
    if 'image_uri' in params:
        input_data['image_uri'] = params.image_uri

    # Process the image URI, if present
    if params.image_uri:
        await storage.verify_blob(params.image_uri, ['image/jpg', 'image/jpeg', 'image/png', 'multipart/form-data'], False)
        image_uri = await storage.generate_download_url(params.image_uri, False)
        input_data['image_uri'] = image_uri
        # input_data['image_uri'] = image_uri.replace(config.BLOB_BASE_URI, config.REDIRECTION_BLOB_BASE_URI)
    # Adding additional info for flexterns
    change_additional_info = False
    if await validations.verify_flextern_talent_by_email(user_email=user_id):
        if params.additional_info:
            change_additional_info = True
            additional_info_exists = await core_service.read_one(Collections.ADDITIONAL_INFO, data_filter={'user_id': user_id})
            if additional_info_exists:
                additional_info_data = TalentsUpdateAdditionInfoDB(**input_data['additional_info']).model_dump(exclude_none=True)
            else:
                additional_info_data = TalentsAdditionInfoCreateDB(user_id=token['user_id'], **input_data['additional_info']).model_dump(exclude_none=True)
            del input_data['additional_info']

    # Process the availability data, if present
    change_availability = False
    if params.availability:
        if not params.availability.timezone:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=localization.EXCEPTION_INVALID_AVAILABILITY_DATA)
        change_availability = True
        availability_exists = await core_service.read_one(Collections.USER_AVAILABILITY, data_filter={'user_id': user_id, 'is_deleted': False})
        if availability_exists:
            availability_data = FlexternsAvailabilityUpdateDB(**input_data['availability']).model_dump(exclude_none=True)
        else:
            availability_data = FlexternsAvailabilityCreateDB(user_id=user_id, **input_data['availability']).model_dump(exclude_none=True)
        del input_data['availability']

    if input_data.get('resume'):
        resume = await file_service.verify_project_files([Document(**input_data['resume'])])
        input_data['resume'] = resume[-1]

    if input_data.get('identity_verification'):
        identity_verification = await file_service.verify_project_files([Document(**input_data['identity_verification'])])
        input_data['identity_verification'] = identity_verification[-1]

    # Update the expertise data for recommendation
    if params.expertise:
        expertises = params.expertise.skills
        if params.expertise.tools:
            expertises.extend(params.expertise.tools)
        data_filter = {'is_deleted': False, 'user_id': user_id}
        user_exists = await core_service.read_one(Collections.ASSESSED_CANDIDATES, data_filter=data_filter)  # checking whether user exists
        if user_exists:
            for test in user_exists['assessments']:
                if 'hidden' in test:
                    if test['hidden'] is False:
                        if 'expertise_id' in test:
                            expertises.append(test['expertise_id'])
            updated_recommendation = AssessmentUpdateRequest(recommendation_id=set(expertises)).model_dump(exclude_none=True)  # have to update the existing master list
            await core_service.update_one(Collections.ASSESSED_CANDIDATES, data_filter={'user_id': user_id}, update={'$set': updated_recommendation})

    # Prepare the talent update data
    talent_update = FlexternTalentInfoDB(**input_data).model_dump(exclude_none=True, exclude_defaults=True)
    if talent_update.get('educational_institute') and talent_update.get('other_educational_institutes') is None:
        talent_update['other_educational_institutes'] = []
    if 'image_uri' not in talent_update and 'image_uri' in input_data:
        talent_update['image_uri'] = input_data['image_uri']
    # Update the talent info and availability in the database transactionally
    async with await core_service.get_session() as session:
        async with session.start_transaction():
            updated_talent = await core_service.update_one(Collections.TALENT_INFO, talent_exists['_id'], update={'$set': talent_update}, session=session)
            if change_availability:
                await core_service.update_one(Collections.USER_AVAILABILITY, data_filter={'user_id': user_id, 'is_deleted': False}, update={'$set': availability_data}, session=session, upsert=True)
            if change_additional_info:
                await core_service.update_one(Collections.ADDITIONAL_INFO, data_filter={'user_id': user_id, 'is_deleted': False}, update={'$set': additional_info_data}, session=session, upsert=True)

    # Update the talent in the external chat service, if necessary
    if params.first_name or params.last_name or params.image_uri or params.availability or params.role or params.tagline:
        await comet_chat_service.update_user(updated_talent, token)

    # Return success message
    return {'message': 'Flextern Updated Successfully'}


async def set_checkpoint_to_complete(token: dict[str, Any]) -> dict[str, Any]:
    """
    Set a checkpoint to complete for a user, but only if they've completed all previous steps.

    Args:
        user_id (str): The ID of the user.

    Returns:
        dict[str, Any]: A dictionary containing the message 'Checkpoint updated successfully'.
    """
    user_id = token['user_id']

    if token['user_type'] != enums.Role.TALENT:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=localization.EXCEPTION_INVALID_USER_TYPE)

    user_details = await core_service.read_one(Collections.USERS, data_filter={'_id': user_id})

    # Check if user has already completed onboarding
    if user_details.get('checkpoint') == enums.Checkpoint.COMPLETE:
        return {'message': 'Onboarding already completed'}

    # Check for required fields in talent_info collection
    talent_info = await core_service.read_one(Collections.TALENT_INFO, data_filter={'user_id': user_id})

    if not talent_info.get('educational_institute') or not talent_info['educational_institute'].get('institution') or not talent_info['educational_institute'].get('education'):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=localization.EXCEPTION_ONBOARDING_INCOMPLETE)

    # If all checks pass, proceed with the update
    user_update = {'$set': {'checkpoint': enums.Checkpoint.COMPLETE}}
    user_details = await core_service.update_one(Collections.USERS, data_filter={'_id': user_id}, update=user_update)

    flextern_invitaions_details = await core_service.read_many(
        Collections.FLEXTERN_INVITATION, data_filter={'invitee.email': user_details['email'], 'invitation_type': enums.FlexternInvitationType.FLEXTERN_PROJECT}
    )
    async with await core_service.get_session() as session:
        async with session.start_transaction():
            if flextern_invitaions_details:
                update_queries = [
                    core_service.update_query(
                        data_filter={'project_id': inv['project_id'], 'org_slug_id': inv['org_slug_id']},
                        update={'$set': {'project_id': inv['project_id'], 'org_slug_id': inv['org_slug_id']}, '$addToSet': {'members': {'user_id': user_id, 'role_id': inv['role_id']}}},
                        upsert=True,
                    )
                    for inv in flextern_invitaions_details
                ]

                # Execute all updates in a single bulk operation
                await core_service.bulk_write(Collections.FLEXTERN_TEAM_INFO, update_queries)

            for flextern_invitation in flextern_invitaions_details:
                legal_client = LegalClient()
                legal_response = await legal_client.assign_workers(flextern_invitation['project_id'], cookies={'access_token': token['access_token']})
                if not legal_response or legal_response['status'] != 'SUCCESS':
                    await session.abort_transaction()
                    raise HTTPException(status.HTTP_500_INTERNAL_SERVER_ERROR, localization.EXCEPTION_LEGAL_SERVICE_ERROR)

            await core_service.update_many(
                Collections.FLEXTERN_INVITATION,
                data_filter={'invitee.email': user_details['email'], 'invitation_type': enums.FlexternInvitationType.FLEXTERN_PROJECT, 'user_status': 'UNREGISTERED'},
                update={'$set': {'user_status': 'REGISTERED', 'invitee.user_id': user_id}},
            )

    return {'message': 'Checkpoint updated successfully'}


async def get_user_details(user_id: str, user_type: enums.Role, _token: dict[str, Any], org_slug_id: Optional[str] = None) -> dict[str, Any]:
    """
    Retrieves the details of a user based on their user ID and user type.

    Args:
        user_id (str): The ID of the user.
        user_type (enums.Role): The type of user.
        org_slug_id (Optional[str]): The slug ID of the organization.
    Returns:
        dict[str, Any]: A dictionary containing the user details. If no user is found, an empty dictionary is returned.
    """
    aggregate_query: list[dict[str, Any]] = []
    pipeline_query: list[dict[str, Any]] = [{'$match': {'$expr': {'$and': [{'$eq': ['$user_id', '$$user_id']}]}}}]
    if user_type == enums.Role.TALENT:
        is_flextern = await validations.verify_flextern_talent_by_email(user_email=user_id)
        pipeline_query.extend(aggregate.TALENT_FLEXTERN_INFO if is_flextern else aggregate.TALENT_INFO)
        aggregate_query = [
            {'$match': {'_id': user_id}},
            {'$lookup': {'from': Collections.COUNTRIES, 'localField': 'country_id', 'foreignField': '_id', 'as': 'phone_country'}},
            {'$unwind': {'path': '$phone_country', 'preserveNullAndEmptyArrays': True}},
            {'$addFields': {'phone_country': {'$ifNull': ['$phone_country', {}]}}},
            {'$lookup': {'from': Collections.USER_AVAILABILITY, 'localField': '_id', 'foreignField': 'user_id', 'as': 'availability'}},
            {'$unwind': {'path': '$availability', 'preserveNullAndEmptyArrays': True}},
            {'$lookup': {'from': Collections.ADDITIONAL_INFO, 'localField': '_id', 'foreignField': 'user_id', 'as': 'additional_info'}},
            {'$unwind': {'path': '$additional_info', 'preserveNullAndEmptyArrays': True}},
            {'$addFields': {'additional_info': {'$ifNull': ['$additional_info', {}]}}},
            {
                '$lookup': {
                    'from': Collections.COUNTRIES,
                    'let': {'country_id': '$additional_info.country'},
                    'pipeline': [{'$match': {'$expr': {'$and': [{'$ne': [{'$type': '$$country_id'}, 'missing']}, {'$eq': ['$_id', '$$country_id']}]}}}, {'$project': {'name': 1}}],
                    'as': 'additional_info.country_info',
                }
            },
            {'$unwind': {'path': '$additional_info.country_info', 'preserveNullAndEmptyArrays': True}},
            {
                '$lookup': {
                    'from': Collections.EDUCATION_INSTITUTES,
                    'let': {'institution_id': '$additional_info.educational_institute.institution'},
                    'pipeline': [{'$match': {'$expr': {'$and': [{'$ne': [{'$type': '$$institution_id'}, 'missing']}, {'$eq': ['$_id', '$$institution_id']}]}}}, {'$project': {'name': 1}}],
                    'as': 'additional_info.educational_institute.institution_info',
                }
            },
            {'$unwind': {'path': '$additional_info.educational_institute.institution_info', 'preserveNullAndEmptyArrays': True}},
            {
                '$lookup': {
                    'from': Collections.EDUCATION,
                    'let': {'degree_id': '$additional_info.educational_institute.degree'},
                    'pipeline': [{'$match': {'$expr': {'$and': [{'$ne': [{'$type': '$$degree_id'}, 'missing']}, {'$eq': ['$_id', '$$degree_id']}]}}}, {'$project': {'name': 1}}],
                    'as': 'additional_info.educational_institute.degree_info',
                }
            },
            {'$unwind': {'path': '$additional_info.educational_institute.degree_info', 'preserveNullAndEmptyArrays': True}},
            {'$addFields': {'availability': {'$ifNull': ['$availability', {}]}}},
            {'$lookup': {'from': Collections.TIMEZONES, 'localField': 'availability.timezone', 'foreignField': '_id', 'as': 'availability.timezone'}},
            {'$unwind': {'path': '$availability.timezone', 'preserveNullAndEmptyArrays': True}},
            {'$lookup': {'from': Collections.TALENT_INFO, 'let': {'user_id': '$_id'}, 'pipeline': pipeline_query, 'as': 'talent_info'}},
            {'$unwind': {'path': '$talent_info', 'preserveNullAndEmptyArrays': True}},
            {'$lookup': {'from': Collections.APP_ROLES, 'localField': 'app_roles', 'foreignField': '_id', 'as': 'roles', 'pipeline': [{'$project': {'name': 1}}]}},
            {'$addFields': {'app_roles': {'$map': {'input': '$roles', 'as': 'role', 'in': '$$role.name'}}}},
        ]
        aggregate_query.append({'$project': constants.TALENT_FLEXTERN_FIELDS if is_flextern else constants.TALENT_FIELDS})
    else:
        pipeline_query.extend(aggregate.CLIENT_INFO)
        aggregate_query = [
            {'$match': {'_id': user_id}},
            {'$lookup': {'from': Collections.COUNTRIES, 'localField': 'country_id', 'foreignField': '_id', 'as': 'phone_country'}},
            {'$unwind': {'path': '$phone_country', 'preserveNullAndEmptyArrays': True}},
            {'$lookup': {'from': Collections.TIMEZONES, 'localField': 'timezone', 'foreignField': 'name', 'as': 'timezone'}},
            {'$unwind': {'path': '$timezone', 'preserveNullAndEmptyArrays': True}},
            {'$addFields': {'phone_country': {'$ifNull': ['$phone_country', {}]}}},
            {'$lookup': {'from': Collections.USER_AVAILABILITY, 'localField': '_id', 'foreignField': 'user_id', 'as': 'availability'}},
            {'$unwind': {'path': '$availability', 'preserveNullAndEmptyArrays': True}},
            {'$addFields': {'availability': {'$ifNull': ['$availability', {}]}}},
            {'$lookup': {'from': Collections.TIMEZONES, 'localField': 'availability.timezone', 'foreignField': '_id', 'as': 'availability.timezone'}},
            {'$unwind': {'path': '$availability.timezone', 'preserveNullAndEmptyArrays': True}},
            {'$lookup': {'from': Collections.CLIENT_INFO, 'let': {'user_id': '$_id'}, 'pipeline': pipeline_query, 'as': 'client_info'}},
            {'$unwind': {'path': '$client_info', 'preserveNullAndEmptyArrays': True}},
            {
                '$lookup': {
                    'from': Collections.FLEXTERN_INVITATION,
                    'let': {'user_id': '$_id'},
                    'pipeline': [
                        {
                            '$match': {
                                '$expr': {
                                    '$and': [
                                        {'$eq': ['$invitee.user_id', '$$user_id']},
                                        {
                                            '$in': [
                                                '$invitation_type',
                                                [
                                                    enums.FlexternInvitationType.FLEXTERN_CLIENT_DELEGATE,
                                                    enums.FlexternInvitationType.FLEXTERN_CLIENT,
                                                    enums.OrganisationUserRole.CORPORATE_ADMIN,
                                                    enums.OrganisationUserRole.DEPARTMENT_ADMIN,
                                                    enums.OrganisationUserRole.PROJECT_ADVISOR,
                                                ],
                                            ]
                                        },
                                    ]
                                }
                            }
                        }
                    ],
                    'as': 'flextern_invitation',
                }
            },
            {
                '$lookup': {
                    'from': Collections.DELEGATE_INVITATIONS,
                    'let': {'user_id': '$_id'},
                    'pipeline': [{'$match': {'$expr': {'$eq': ['$invitee.user_id', '$$user_id']}}}],
                    'as': 'delegate_invitation',
                }
            },
            {
                '$addFields': {
                    'invitation': {
                        '$cond': {
                            'if': {'$gt': [{'$size': {'$ifNull': ['$flextern_invitation', []]}}, 0]},
                            'then': {'$arrayElemAt': ['$flextern_invitation', 0]},
                            'else': {'$cond': {'if': {'$gt': [{'$size': {'$ifNull': ['$delegate_invitation', []]}}, 0]}, 'then': {'$arrayElemAt': ['$delegate_invitation', 0]}, 'else': None}},
                        }
                    }
                }
            },
            {
                '$lookup': {
                    'from': Collections.CLIENT_INFO,
                    'let': {'inviter_id': {'$cond': {'if': {'$ne': ['$invitation', None]}, 'then': '$invitation.invited_by.user_id', 'else': None}}},
                    'pipeline': [{'$match': {'$expr': {'$and': [{'$ne': ['$$inviter_id', None]}, {'$eq': ['$user_id', '$$inviter_id']}]}}}],
                    'as': 'admin_client_info',
                }
            },
            {
                '$lookup': {
                    'from': Collections.ORGANIZATION,
                    'let': {'org_slug_id': '$invitation.org_slug_id'},
                    'pipeline': [{'$match': {'$expr': {'$eq': ['$org_slug_id', '$$org_slug_id']}}}, {'$project': {'company_name': 1, '_id': 0, 'company_logo': 1}}],
                    'as': 'org_info',
                }
            },
            {'$unwind': {'path': '$org_info', 'preserveNullAndEmptyArrays': True}},
            {
                '$lookup': {
                    'from': Collections.CLIENT_INFO,
                    'let': {'invitee_id': {'$cond': {'if': {'$ne': ['$invitation', None]}, 'then': '$invitation.invitee.user_id', 'else': None}}},
                    'pipeline': [{'$match': {'$expr': {'$and': [{'$ne': ['$$invitee_id', None]}, {'$eq': ['$user_id', '$$invitee_id']}]}}}],
                    'as': 'client_info',
                }
            },
            {
                '$lookup': {
                    'from': Collections.USER_ORGANIZATION_SCOPE,
                    'let': {'user_id': '$_id'},
                    'pipeline': [{'$match': {'$expr': {'$and': [{'$eq': ['$assigned_to.entity_id', '$$user_id']}, {'$eq': ['$org_unit.unit_type', enums.OrganizationUnitType.DEPARTMENT]}]}}}],
                    'as': 'user_organization_scope',
                }
            },
            {'$unwind': {'path': '$user_organization_scope', 'preserveNullAndEmptyArrays': True}},
            {
                '$lookup': {
                    'from': Collections.USER_ORGANIZATION_SCOPE,
                    'let': {'user_id': '$_id'},
                    'pipeline': [
                        {'$match': {'$expr': {'$and': [{'$eq': ['$assigned_to.entity_id', '$$user_id']}, {'$eq': ['$org_unit.unit_type', enums.OrganizationUnitType.COHORT]}]}}},
                        {'$limit': 1},
                    ],
                    'as': 'cohort_organization_scope',
                }
            },
            {'$unwind': {'path': '$cohort_organization_scope', 'preserveNullAndEmptyArrays': True}},
            {
                '$lookup': {
                    'from': Collections.COHORT,
                    'let': {'cohort_id': '$cohort_organization_scope.org_unit.unit_id'},
                    'pipeline': [{'$match': {'$expr': {'$eq': ['$_id', '$$cohort_id']}}}],
                    'as': 'cohort_info',
                }
            },
            {'$unwind': {'path': '$cohort_info', 'preserveNullAndEmptyArrays': True}},
            {
                '$lookup': {
                    'from': Collections.DEPARTMENT,
                    'let': {'department_id': {'$ifNull': ['$cohort_info.department_id', '$user_organization_scope.org_unit.unit_id']}},
                    'pipeline': [{'$match': {'$expr': {'$eq': ['$_id', '$$department_id']}}}, {'$project': {'department_name': 1}}],
                    'as': 'department_info',
                }
            },
            {'$unwind': {'path': '$department_info', 'preserveNullAndEmptyArrays': True}},
            {'$unwind': {'path': '$client_info', 'preserveNullAndEmptyArrays': True}},
            {'$addFields': {'client_info.company_name': '$org_info.company_name', 'admin_client_info.company_name': '$org_info.company_name', 'client_info.company_logo': '$org_info.company_logo'}},
            {'$unwind': {'path': '$admin_client_info', 'preserveNullAndEmptyArrays': True}},
            {'$lookup': {'from': Collections.APP_ROLES, 'localField': 'app_roles', 'foreignField': '_id', 'as': 'roles', 'pipeline': [{'$project': {'name': 1}}]}},
            {'$addFields': {'app_roles': {'$map': {'input': '$roles', 'as': 'role', 'in': '$$role.name'}}}},
            {'$addFields': {'role_label': {'$arrayElemAt': [{'$ifNull': ['$app_roles', []]}, 0]}}},
            {
                '$addFields': {
                    'role_label': {
                        '$switch': {
                            'branches': [
                                {'case': {'$eq': ['$role_label', 'CORPORATE_ADMIN']}, 'then': 'Corporate Admin'},
                                {'case': {'$eq': ['$role_label', 'DEPARTMENT_ADMIN']}, 'then': 'Department Admin'},
                                {'case': {'$eq': ['$role_label', 'FLEXTERN_CLIENT']}, 'then': 'Flextern Client'},
                                {'case': {'$eq': ['$role_label', 'PROJECT_ADVISOR']}, 'then': 'Project Advisor'},
                                {'case': {'$eq': ['$role_label', 'FLEXTERN_CLIENT_DELEGATE']}, 'then': 'Flextern Client Delegate'},
                            ],
                            'default': 'Flextern User',
                        }
                    }
                }
            },
            {
                '$addFields': {
                    'client_info.department.name': {'$ifNull': ['$department_info.department_name', '$client_info.department']},
                    'client_info.department._id': {'$ifNull': ['$department_info._id', '$client_info.department_id']},
                }
            },
            {'$project': constants.CLIENT_FIELDS},
        ]
    user_details = await core_service.query_read(Collections.USERS, aggregate_query)
    user_details = user_details[0] if user_details else {}

    if user_type == enums.Role.TALENT:
        if user_details.get('resume'):
            user_details['resume']['download_url'] = await storage.get_presigned_download_url(user_details['resume']['file_key'], is_private=True, expires_delta=timedelta(minutes=10))

    if await validations.verify_flextern_talent(user_data=user_details):
        if user_details['additional_info'].get('identity_verification'):
            user_details['additional_info']['identity_verification']['download_url'] = await storage.get_presigned_download_url(
                user_details['additional_info']['identity_verification']['file_key'], is_private=True, expires_delta=timedelta(minutes=10)
            )

    if user_details['is_flextern'] is False:
        return user_details

    if await validations.verify_flextern_talent(user_data=user_details) or await validations.verify_flextern_client(user_data=user_details):
        acceptance_status = await legal.get_document_data(user_type=user_type, user_id=user_id)

        # Set is_tnc_accepted to true only if BOTH documents are accepted
        user_details['is_tnc_accepted'] = all(doc['accepted'] for doc in acceptance_status)
    return user_details


async def get_user_profile_percentage(user_id: str, user_type: enums.Role) -> dict[str, Any]:
    """
    Asynchronously gets the user profile percentage.

    Args:
        user_id (str): A string representing the user ID.
        user_type (enums.Role): A string representing the user type.

    Returns:
        dict[str, Any]: A dictionary containing the user profile percentage.
    """
    projection: dict[str, Any] = {
        '_id': 0,
        'user_id': 0,
        'created_at': 0,
        'updated_at': 0,
        'is_deleted': 0,
        'availability._id': 0,
        'availability.user_id': 0,
        'availability.created_at': 0,
        'availability.updated_at': 0,
        'availability.is_deleted': 0,
        'projects_listed_count': 0,
        'flextern': 0,
        'trumio_talent': 0,
        'rating': 0,
        'projects_worked_on_count': 0,
    }
    collection_name = Collections.TALENT_INFO if user_type == enums.Role.TALENT else Collections.CLIENT_INFO
    if user_type == enums.Role.CLIENT:
        projection['payment_account'] = 0
    aggregate_query: list[dict[str, Any]] = [
        {'$match': {'user_id': user_id}},
        {'$lookup': {'from': Collections.USER_AVAILABILITY, 'localField': 'user_id', 'foreignField': 'user_id', 'as': 'availability'}},
        {'$unwind': {'path': '$availability', 'preserveNullAndEmptyArrays': True}},
        {'$lookup': {'from': Collections.PAYMENT_ACCOUNTS, 'localField': 'user_id', 'foreignField': 'user_id', 'as': 'payment_account'}},
        {'$unwind': {'path': '$payment_account', 'preserveNullAndEmptyArrays': True}},
        {'$addFields': {'availability': {'$ifNull': ['$availability', {}]}, 'payment_account': {'$ifNull': ['$payment_account', {}]}}},
        {'$project': projection},
    ]
    user_details = await core_service.query_read(collection_name, aggregate_query)
    user_details = user_details[0] if user_details else {}
    total_values, empty_keys = count_empty_fields(user_details)
    filled_values = total_values - len(empty_keys)
    percentage = round((filled_values / total_values) * 100)
    return {'profile_completed': percentage, 'values_missing': empty_keys}


async def get_flextern_profile_percentage(user_id: str) -> dict[str, Any]:
    """
    Asynchronously gets the user profile percentage.

    Args:
        user_id (str): A string representing the user ID.
        user_type (enums.Role): A string representing the user type.

    Returns:
        dict[str, Any]: A dictionary containing the user profile percentage.
    """
    projection: dict[str, Any] = {
        '_id': 0,
        'user_id': 0,
        'created_at': 0,
        'updated_at': 0,
        'is_deleted': 0,
        'rating': 0,
        'projects_worked_on_count': 0,
        'currency_preference': 0,
        'hourly_rate': 0,
        'work_experience': 0,
        'flextern': 0,
        'trumio_talent': 0,
        'languages_read': 0,
        'current_residency': 0,
        'image_uri': 0,
        'other_educational_institutes': 0,
    }
    collection_name = Collections.TALENT_INFO

    aggregate_query: list[dict[str, Any]] = [
        {'$match': {'user_id': user_id}},
        {'$lookup': {'from': Collections.ADDITIONAL_INFO, 'localField': 'user_id', 'foreignField': 'user_id', 'as': 'additional_info'}},
        {'$unwind': {'path': '$additional_info', 'preserveNullAndEmptyArrays': True}},
        {'$addFields': {'additional_info': {'$ifNull': ['$additional_info', {}]}}},
        {'$project': projection},
    ]
    user_details = await core_service.query_read(collection_name, aggregate_query)
    if user_details:
        user_details = user_details[0]
    else:
        return {'profile_completed': 0, 'values_missing': 0}
    total_values, empty_keys = count_empty_fields(user_details)
    filled_values = total_values - len(empty_keys)
    percentage = round((filled_values / total_values) * 100)
    return {'profile_completed': percentage, 'values_missing': empty_keys}


async def get_flextern_status(user_id: str) -> dict[str, Any]:

    talent_exists = await core_service.read_one(Collections.TALENT_INFO, data_filter={'user_id': user_id})
    token_data_response = {}
    if talent_exists:
        # if talent exists and keys exist then returns talent_info
        return talent_exists
    # if talent doesn't exists then keys don't exist, update with check values
    if await validations.verify_flextern_talent_by_email(user_email=user_id):
        token_data_response['flextern'] = True
        token_data_response['trumio_talent'] = False
    else:
        token_data_response['flextern'] = False
        token_data_response['trumio_talent'] = True
    return token_data_response


async def report_user(token: dict[str, Any], params: UserReportRequest) -> dict[str, Any]:
    """
    Report a user.

    Args:
        token (dict[str, Any]): The user's access token.
        params (UserReportRequest): The report parameters.

    Returns:
        dict[str, Any]: A dictionary with a success message.
    """
    # Get the ID of the user reporting the other user
    reporter_id = token['user_id']

    # Check if the user has already been reported by the same reporter
    reported_already = await core_service.read_one(Collections.REPORTED_USERS, data_filter={'user_id': params.user_id, 'reported_by': {'user_id': reporter_id, 'user_type': token['user_type']}})
    if reported_already:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=localization.EXCEPTION_REPORTED_ALREADY)

    # Get user details of the reported user
    user_details = await core_service.read_one(Collections.USERS, data_filter={'_id': params.user_id})

    # Create a dictionary from the report parameters and add reporter and user type information
    params_dict = params.model_dump()
    params_dict['reported_by'] = {'user_id': reporter_id, 'user_type': token['user_type']}
    params_dict['user_type'] = user_details['user_type']

    # Create a UserReportDB object from the parameters dictionary
    reported_user = UserReportDB(**params_dict)

    # Create a new reported user entry
    await core_service.create_one(Collections.REPORTED_USERS, data=reported_user.model_dump())

    return {'message': 'User Reported Successfully'}


# Helper functions:


def count_empty_fields(dictionary: dict[str, Any]) -> tuple[int, list[str]]:
    """
    Count the number of empty fields in a dictionary.

    Args:
        dictionary (dict): The dictionary to be checked for empty fields.
        current_key (str, optional): The current key in the recursive call. Defaults to ''.

    Returns:
        Tuple[int, List[str]]: A tuple containing the total number of fields and a list of empty fields.
    """
    total_fields = 0
    empty_fields = []

    for key, value in dictionary.items():
        total_fields += 1

        if key in ['expertise', 'project_area_of_interest'] and value['skills'] == []:
            empty_fields.append(key)
            continue
        if key in ['current_residency', 'office_address'] and value['country'] == '':
            empty_fields.append(key)
            continue
        if key in ['educational_institute']:
            if isinstance(value, dict) and value.get('institution') == '':
                empty_fields.append(key)
            continue
        if key == 'payment_account':
            if value == {}:
                empty_fields.append(key)
            else:
                payment_status = value.get('status')
                if payment_status != 'ACTIVE':
                    empty_fields.append(key)
            continue
        if value == '' or value == [] or value is None or value == {} or value == 0:
            empty_fields.append(key)

    return total_fields, empty_fields


async def get_talent(talent_id: str, validate_only: bool = False) -> Optional[dict[str, Any]]:
    """
    Retrieves talent information from the database.

    Args:
        talent_id (str): The ID of the talent to retrieve.
        validate_only (bool, optional): Flag indicating whether to only validate the talent exists without returning it. Defaults to False.

    Returns:
        Optional[dict[str, Any]]: The talent information if found, None if validate_only is True.

    Raises:
        HTTPException: If the talent with the given ID is not found.
    """
    # Retrieve the talent from the database
    talent = await core_service.read_one(Collections.TALENT_INFO, data_filter={'user_id': talent_id})

    # Check if talent exists
    if not talent:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=localization.EXCEPTION_TALENT_NOT_FOUND)

    # Return the talent information if validate_only is False
    return None if validate_only else talent


async def check_mandatory_profile_details(token: dict[str, Any]) -> dict[str, bool]:
    """
    Checks if all mandatory profile details are present for the talent, for enabling Intern Hiring.

    Args:
        token: Auth token of the talent.

    Returns:
        Dictionary containing a boolean key indicating if all mandatory profile details are present.
    """

    data = {'profile_details_present': False}
    user_id = token.get('user_id')

    existing_talent = await core_service.read_one(Collections.TALENT_INFO, data_filter={'user_id': user_id})

    if not existing_talent:
        return data

    # Check residency details
    current_residency = existing_talent.get(enums.PersonalMandatoryUserDetails.CURRENT_RESIDENCY, {})
    if not all(current_residency.get(field) for field in [enums.PersonalMandatoryUserDetails.CITY, enums.PersonalMandatoryUserDetails.STATE, enums.PersonalMandatoryUserDetails.COUNTRY]):
        return data

    # Check personal info
    if not all(existing_talent.get(field) for field in [enums.PersonalMandatoryUserDetails.PROFESSIONAL_INTRO, enums.PersonalMandatoryUserDetails.ROLE, enums.PersonalMandatoryUserDetails.TAGLINE]):
        return data

    # Check education and skills
    if not existing_talent.get(enums.EducationMandatoryUserDetails.EDUCATIONAL_INSTITUTE) or not existing_talent.get(enums.EducationMandatoryUserDetails.EXPERTISE, {}).get(
        enums.EducationMandatoryUserDetails.SKILLS
    ):
        return data

    # assesment_candidates = config.ASSESMENT_RECIPIENTS

    # # Check talent availability
    # talent_availability = await core_service.read_one(Collections.USER_AVAILABILITY, data_filter={'user_id': user_id})
    # if not talent_availability or existing_user['email'] not in assesment_candidates:
    #     return data

    data['profile_details_present'] = True
    return data
