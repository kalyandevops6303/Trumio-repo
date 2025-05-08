import io
import uuid
from datetime import timedelta
from typing import Any

import pandas as pd
from fastapi import HTTPException, status

from app.server.config import config
from app.server.database import core_data as core_service
from app.server.models.file_upload import Document, OrganizationBulkInvitationsFileKeys
from app.server.services import auth_manager, validations
from app.server.static import enums, localization
from app.server.static.collections import Collections
from app.server.utils import date_utils, file_utils
from app.server.vendor import storage
from app.server.vendor.client import redis_client


async def get_profile_upload_url(filename: str, token: dict[str, Any]) -> dict[str, Any]:
    """
    Generate a presigned upload URL for the user's profile image.

    Args:
        filename (str): The name of the file to upload.
        token (dict[str, Any]): The user's authentication token.

    Returns:
        dict[str, Any]: A dictionary containing the upload URL and file key.
    """
    # Extract the user ID from the token
    user_id = token['user_id']

    # Generate the file path based on the user ID and filename
    folder = f'profile/{user_id}'
    filepath = file_utils.get_temp_file_path(folder=folder, filename=filename)

    # Generate the presigned upload URL with a 2-minute expiration time
    upload_url = await storage.generate_presigned_upload_url(file_key=filepath, is_private=False, expires_delta=timedelta(minutes=2))

    # Return the upload URL and file key
    return {'upload_url': upload_url, 'file_key': filepath}


async def get_project_upload_url(filename: str, user_id: str) -> dict[str, Any]:
    """
    Generate a presigned upload URL for a project file.

    Args:
        filename (str): The name of the file.
        user_id (str): The ID of the user.

    Returns:
        dict[str, Any]: A dictionary containing the upload URL and the file key.
    """
    # Get the temporary file path for the project upload
    filepath = file_utils.get_temp_file_path(folder=f'projects/{user_id}/', filename=filename)

    # Generate a presigned upload URL for the file
    upload_url = await storage.generate_presigned_upload_url(file_key=filepath, is_private=True, expires_delta=timedelta(minutes=5))

    # Return the upload URL and the file key
    return {'upload_url': upload_url, 'file_key': filepath}


async def get_team_logo_upload_url(filename: str, token: dict[str, Any]) -> dict[str, Any]:
    """
    Generate a presigned upload URL for a team logo file.

    Args:
        filename (str): The name of the file.
        token (dict[str, Any]): The user's token.

    Returns:
        dict[str, Any]: A dictionary containing the upload URL and file key.
    """
    # Extract the user ID from the token
    user_id = token['user_id']

    # Generate the file path for the team logo
    filepath = file_utils.get_temp_file_path(folder=f'teams/{user_id}', filename=filename)

    # Generate the presigned upload URL
    upload_url = await storage.generate_presigned_upload_url(file_key=filepath, is_private=False, expires_delta=timedelta(minutes=2))

    # Return the upload URL and file key
    return {'upload_url': upload_url, 'file_key': filepath}


async def get_file_upload_url(filename: str, folder: str, unique_id: str, is_private: bool = True, expires_delta_in_min: int = 5) -> dict[str, Any]:
    """
    Generates a presigned upload URL for a file.

    Args:
        filename (str): The name of the file.
        folder (str): The folder where the file will be uploaded.
        unique_id (str): A unique identifier for the file.
        is_private (bool, optional): A flag indicating whether the uploaded file should be private. Defaults to True.
        expires_delta_in_min (int, optional): The expiration time for the presigned URL in minutes. Defaults to 5.

    Returns:
        dict[str, Any]: A dictionary containing the generated upload URL and the file key.
    """
    filepath = file_utils.get_temp_file_path(folder=f'{folder}/{unique_id}/', filename=filename)

    expires_delta = timedelta(minutes=expires_delta_in_min)
    upload_url = await storage.generate_presigned_upload_url(file_key=filepath, is_private=is_private, expires_delta=expires_delta)

    return {'upload_url': upload_url, 'file_key': filepath}


async def get_bulk_upload_url(filename: str, folder: str, unique_id: str, is_private: bool = True, expires_delta_in_min: int = 5) -> dict[str, Any]:
    """
    Generates a presigned upload URL for a bulk upload.

    ### Args:
    - **filename**: The name of the file to upload.
    - **folder**: The folder where the file will be uploaded.
    - **unique_id**: A unique identifier for the file.
    - **is_private**: A flag indicating whether the uploaded file should be private. Defaults to True.
    - **expires_delta_in_min**: The expiration time for the presigned URL in minutes. Defaults to 5.

    Returns:
        dict[str, Any]: A dictionary containing the generated upload URL and the file key.
    """
    existing_client = await validations.check_client(unique_id)
    filepath = file_utils.get_temp_file_path(folder=f'{folder}/{existing_client["org_slug_id"]}/{unique_id}/', filename=filename)

    expires_delta = timedelta(minutes=expires_delta_in_min)
    upload_url = await storage.generate_presigned_upload_url(file_key=filepath, is_private=is_private, expires_delta=expires_delta)

    return {'upload_url': upload_url, 'file_key': filepath}


# Assuming these are correctly imported/available in the scope:
# import app.server.database.core_data as core_service
# from app.server.vendor import storage
# from app.server.static.collections import Collections
# from app.server.utils import date_utils, file_utils
# from app.server.config import config # Needed if storage.upload_blob_content is implemented like download_blob_content

# Placeholder for an assumed function to upload raw bytes content to storage.
# If this doesn't exist, it needs to be implemented in `app/server/vendor/storage.py`
# or replaced with the generate_presigned_upload_url + httpx PUT pattern.


async def _download_and_parse_csv(file_key: str, is_private: bool = False) -> pd.DataFrame:
    """Downloads CSV content from storage and parses it into a DataFrame."""
    try:
        csv_content_bytes = await storage.download_blob_content(file_key, is_private=is_private)
        csv_file_like_object = io.BytesIO(csv_content_bytes)
        df = pd.read_csv(csv_file_like_object)
        if 'reason' not in df.columns:
            df['reason'] = ''  # Initialize reason column if not present
        df['reason'] = df['reason'].astype(str)  # Ensure reason column is string type
        return df
    except pd.errors.EmptyDataError:
        # Return an empty DataFrame with a reason column if the CSV is empty
        return pd.DataFrame(columns=['reason'])
    except pd.errors.ParserError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f'Invalid CSV format: {e}') from e
    except Exception as e:
        # Log unexpected errors
        # logger.exception(f"Error downloading or parsing CSV {file_key}: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f'Failed to read or parse the uploaded file: {e}') from e


def _append_reason(existing_reason: str, new_reason: str) -> str:
    """Appends a new reason to an existing reason string, handling empty cases."""
    if pd.isna(existing_reason) or existing_reason.strip() == '':
        return new_reason

    return f'{existing_reason.strip()} {new_reason}'


def _validate_email_column(df: pd.DataFrame) -> pd.DataFrame:
    """Validates the 'email' column for presence and format."""
    if 'Email' not in df.columns:
        # If email column is missing entirely, mark all rows as invalid.
        df['reason'] = df['reason'].apply(lambda x: _append_reason(x, 'Email column is missing.'))
        return df  # No further email validation possible

    # Convert to string and strip whitespace
    df['Email'] = df['Email'].astype(str).str.strip()

    # Condition 1: Email missing or empty
    email_missing = df['Email'] == ''
    df.loc[email_missing, 'reason'] = df.loc[email_missing, 'reason'].apply(lambda x: _append_reason(x, 'Email is missing.'))

    # Condition 2: Email Format Validation (only for non-missing emails)
    email_present = ~email_missing
    if email_present.any():
        email_regex = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        invalid_email_format = email_present & ~df['Email'].str.match(email_regex, na=False)
        df.loc[invalid_email_format, 'reason'] = df.loc[invalid_email_format, 'reason'].apply(lambda x: _append_reason(x, 'Invalid email format.'))
    return df


def _validate_name_column(df: pd.DataFrame, column_name: str, column_display_name: str) -> pd.DataFrame:
    """Validates a name column (e.g., 'first_name', 'last_name') for presence and character set, ignoring NaN values."""
    if column_name not in df.columns:
        # If the column doesn't exist, we cannot validate it. Return early.
        # Optionally, we could add a reason here if a missing column is considered an error for all rows.
        # df['reason'] = df['reason'].apply(lambda x: _append_reason(x, f'{column_display_name} column is missing.'))
        return df  # Skip validation if column doesn't exist

    # Create masks for NaN and non-NaN values in the original column
    is_na_mask = df[column_name].isna()
    is_not_na_mask = ~is_na_mask

    # Process only non-NaN values
    if is_not_na_mask.any():
        # Convert only non-NaN values to string and strip whitespace.
        # Apply this transformation directly to the DataFrame slice.
        df.loc[is_not_na_mask, column_name] = df.loc[is_not_na_mask, column_name].astype(str).str.strip()

        name_regex = r"^[A-Za-z\s'-]+$"

        # --- Validation on non-NaN values ---

        # Check a: Empty or just whitespace (among non-NaN values)
        # Create a boolean mask for rows that are not NaN AND are empty strings after stripping
        name_empty_on_not_na = is_not_na_mask & (df[column_name] == '')
        if name_empty_on_not_na.any():
            # Apply the reason only to these specific rows
            df.loc[name_empty_on_not_na, 'reason'] = df.loc[name_empty_on_not_na, 'reason'].apply(lambda x: _append_reason(x, f'{column_display_name} cannot be empty or just whitespace.'))

        # Check b: Invalid characters (among non-NaN and non-empty values)
        # Create a boolean mask for rows that are not NaN AND not empty after stripping
        name_present_and_not_empty_on_not_na = is_not_na_mask & ~name_empty_on_not_na  # Reuse the empty check mask
        if name_present_and_not_empty_on_not_na.any():
            # Apply regex check only to these relevant rows' column values
            # Note: Using .loc ensures we operate on the correct subset and avoid potential issues
            invalid_chars_mask = name_present_and_not_empty_on_not_na & ~df.loc[name_present_and_not_empty_on_not_na, column_name].str.match(name_regex, na=False)

            if invalid_chars_mask.any():
                # Apply the reason only to rows with invalid characters (that were not NaN and not empty)
                df.loc[invalid_chars_mask, 'reason'] = df.loc[invalid_chars_mask, 'reason'].apply(lambda x: _append_reason(x, f'{column_display_name} contains invalid characters.'))

    # Rows where the original value was NaN are ignored by the masks above and won't have validation reasons added by this function.
    return df


async def _check_active_invitations(df: pd.DataFrame) -> pd.DataFrame:
    """Checks for active invitations for potentially valid emails."""
    # Identify rows initially considered valid (no reason yet) and have a present, non-empty email
    # This focuses the DB query on relevant emails.
    potentially_valid_invite_mask = (df['reason'] == '') & ('Email' in df.columns) & (df['Email'].astype(str).str.strip() != '')

    unique_emails_to_check = []
    if potentially_valid_invite_mask.any():
        unique_emails_to_check = df.loc[potentially_valid_invite_mask, 'Email'].unique().tolist()
        # Ensure emails are valid strings
        unique_emails_to_check = [email for email in unique_emails_to_check if isinstance(email, str) and email.strip()]

    if not unique_emails_to_check:
        return df  # No emails to check

    emails_with_active_invitations = set()
    current_time = date_utils.get_current_timestamp()

    # Query ORGANISATION invitations
    org_invitations = await core_service.read_many(Collections.FLEXTERN_INVITATION, data_filter={'invitee.email': {'$in': unique_emails_to_check}})
    for inv in org_invitations:
        invitee = inv.get('invitee', {})
        if invitee.get('email') and invitee.get('token_expiry') and current_time < invitee['token_expiry']:
            emails_with_active_invitations.add(invitee['email'])

    # Query FLEXTERN invitations
    try:
        flextern_invitations = await core_service.read_many(Collections.FLEXTERN_INVITATIONS, data_filter={'invitee.email': {'$in': unique_emails_to_check}})
        for inv in flextern_invitations:
            invitee = inv.get('invitee', {})
            if invitee.get('email') and invitee.get('token_expiry') and current_time < invitee['token_expiry']:
                emails_with_active_invitations.add(invitee['email'])
    except AttributeError:
        # logger.warning("FLEXTERN_INVITATIONS collection not found or accessible.")
        pass

    # Apply reason for active invitations only to the potentially valid rows identified earlier
    active_invitation_mask = potentially_valid_invite_mask & df['Email'].isin(emails_with_active_invitations)
    df.loc[active_invitation_mask, 'reason'] = df.loc[active_invitation_mask, 'reason'].apply(lambda x: _append_reason(x, 'Active invitation already exists.'))

    return df


async def _check_existing_users(df: pd.DataFrame) -> pd.DataFrame:
    """Checks for existing users based on emails."""
    potentially_valid_user_mask = (df['reason'] == '') & ('Email' in df.columns) & (df['Email'].astype(str).str.strip() != '')

    unique_emails_to_check = []
    if potentially_valid_user_mask.any():
        unique_emails_to_check = df.loc[potentially_valid_user_mask, 'Email'].unique().tolist()
        unique_emails_to_check = [email for email in unique_emails_to_check if isinstance(email, str) and email.strip()]

    if not unique_emails_to_check:
        return df

    existing_users = await core_service.read_many(
        Collections.USERS,
        data_filter={
            'email': {'$in': unique_emails_to_check},
            'checkpoint': {'$in': [enums.Checkpoint.ACCOUNT_DETAILS.value, enums.Checkpoint.PROFILE_DETAILS.value, enums.Checkpoint.COMPLETE.value]},
        },
    )

    emails_of_existing_users = {user['email'] for user in existing_users if 'email' in user}

    # Apply reason for existing users only to the potentially valid rows identified earlier
    existing_user_mask = potentially_valid_user_mask & df['Email'].isin(emails_of_existing_users)
    df.loc[existing_user_mask, 'reason'] = df.loc[existing_user_mask, 'reason'].apply(lambda x: _append_reason(x, 'User already exists and has onboarded'))

    return df


async def _process_invalid_rows(invalid_rows_df: pd.DataFrame, is_private_report: bool = False, org_slug_id: str = None, unique_id: str = None) -> Any:
    """Handles the processing of invalid rows: generating, uploading CSV report, and returning its file key."""
    if invalid_rows_df.empty:
        return None

    try:
        # Fill NaN values in specific columns with empty strings before saving

        invalid_csv_buffer = io.StringIO()
        invalid_rows_df.to_csv(invalid_csv_buffer, index=False)
        invalid_csv_content_bytes = invalid_csv_buffer.getvalue().encode('utf-8')
        invalid_csv_buffer.close()

        report_uuid = uuid.uuid4()
        invalid_file_key = f'invitation_organisation_bulk_upload/{org_slug_id}/{unique_id}/reports/bulk_upload_errors/{report_uuid}.csv'

        container_name = config.AZURE_PRIVATE_BLOB_CONTAINER_NAME if is_private_report else config.AZURE_PUBLIC_BLOB_CONTAINER_NAME
        # Use the internal function that accepts bytes directly
        # The blob name (file_key) is already constructed above
        await storage.upload_file_to_blob_storage(container_name=container_name, file_bytes=invalid_csv_content_bytes, blob_name=invalid_file_key, content_type='text/csv')

        # Return the file key instead of the URL
        return invalid_file_key

    except Exception as e:
        # logger.exception(f"Failed to process or upload invalid rows report: {e}")
        # Decide if this failure should prevent the valid rows from being returned.
        # Here, we raise an exception, halting the process.
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f'Failed to generate or upload the validation report: {e}') from e


async def get_bulk_upload_validation(file_key: str, token: dict[str, Any]) -> dict[str, Any]:
    """
    Validates rows in a bulk upload CSV file, generates a report for invalid rows.

    Args:
        file_key (str): The key of the uploaded CSV file in blob storage.

    Returns:
        dict[str, Any]: {
            'valid_rows': list[dict],
            'invalid_rows_download_url': str | None
        }

    Raises:
        HTTPException: For file access errors, invalid CSV format, or report generation issues.
    """
    # Configuration for report privacy
    existing_client = await validations.check_client(token['user_id'])
    try:
        # 1. Verify Blob Exists and is CSV
        await storage.verify_blob(file_key, ['text/csv'], is_private=True)  # Assuming original file has same privacy expectation as report

        # 2. Download and Parse CSV
        df = await _download_and_parse_csv(file_key, is_private=True)

        # Handle completely empty CSV file after parsing
        if df.empty and 'reason' not in df.columns:
            return {'valid_rows': [], 'invalid_rows_download_url': None}

        # 3. Apply Validations
        df = _validate_email_column(df)
        df = _validate_name_column(df, 'First Name', 'First name')
        df = _validate_name_column(df, 'Last Name', 'Last name')
        # Add other column validations here if needed
        df['First Name'] = df['First Name'].fillna('').astype(str)
        df['Last Name'] = df['Last Name'].fillna('').astype(str)

        df = await _check_existing_users(df)
        df = await _check_active_invitations(df)

        # 4b. Check for Existing Users

        # 5. Separate Valid and Invalid Rows
        # Ensure 'reason' column exists and handle potential NaN/None before comparison
        df['reason'] = df['reason'].fillna('').astype(str)

        invalid_rows_mask = df['reason'] != ''
        valid_rows_df = df[~invalid_rows_mask]
        invalid_rows_df = df[invalid_rows_mask]

        # 6. Process Invalid Rows and Get Report File Key
        invalid_rows_file_key = await _process_invalid_rows(invalid_rows_df, is_private_report=True, org_slug_id=existing_client['org_slug_id'], unique_id=token['user_id'])

        # 7. Generate Download URL if report exists
        invalid_rows_download_url = None

        if invalid_rows_file_key:
            invalid_rows_download_url = await storage.get_presigned_download_url(file_key=invalid_rows_file_key, is_private=True, expires_delta=timedelta(hours=1))  # Or make configurable
        invalid_rows = invalid_rows_df.to_dict('records')
        org_bulk_file = OrganizationBulkInvitationsFileKeys(user_file_key=file_key, error_file_key=invalid_rows_file_key, user_id=token['user_id'], invalid_rows=invalid_rows)
        created_org_bulk_file = await core_service.create_one(Collections.ORGANIZATION_BULK_INVITATIONS_FILE_KEYS, data=org_bulk_file.model_dump())

        # 8. Prepare Output
        # Drop the helper 'reason' column from valid rows before returning
        valid_rows = valid_rows_df.drop(columns=['reason'], errors='ignore').to_dict('records')

        return {'valid_rows': valid_rows, 'invalid_rows_download_url': invalid_rows_download_url, 'org_bulk_file_id': created_org_bulk_file['_id']}

    except HTTPException as http_exc:
        # Re-raise exceptions related to file access, parsing, or report generation
        raise http_exc
    except Exception as e:
        # Catch-all for unexpected errors during the validation process
        # logger.exception(f"Unexpected error during bulk upload validation for file {file_key}: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f'An unexpected error occurred during validation: {e}') from e


# pylint: disable=all
# flake8: noqa
async def get_bulk_upload_file_invalid_rows_paginated(org_bulk_file_id: str, page: int = 1, page_size: int = 10, token: dict[str, Any] = None) -> dict[str, Any]:
    """
    Get the bulk upload file invalid rows paginated.
    """
    await validations.check_client(token['user_id'])
    org_bulk_file = await core_service.read_one(Collections.ORGANIZATION_BULK_INVITATIONS_FILE_KEYS, data_filter={'_id': org_bulk_file_id})

    if not org_bulk_file:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='Organization bulk file not found')

    if not org_bulk_file.get('invalid_rows'):
        return {'invalid_rows': [], 'total_pages': 0}

    if (page - 1) * page_size >= len(org_bulk_file['invalid_rows']):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='Page number is out of range')

    metadata = {'current_page': page, 'page_size': page_size, 'total_records': len(org_bulk_file['invalid_rows']), 'has_next_page': page * page_size < len(org_bulk_file['invalid_rows'])}

    return {'invalid_rows': org_bulk_file['invalid_rows'][page_size * (page - 1) : page_size * page], 'metadata': metadata}


async def get_flextern_file_upload_url(filename: str, folder: str, unique_id: str, is_private: bool = True, expires_delta_in_min: int = 5) -> dict[str, Any]:
    """
    Generates a presigned upload URL for a file.

    Args:
        filename (str): The name of the file.
        folder (str): The folder where the file will be uploaded.
        unique_id (str): A unique identifier for the file.
        is_private (bool, optional): A flag indicating whether the uploaded file should be private. Defaults to True.
        expires_delta_in_min (int, optional): The expiration time for the presigned URL in minutes. Defaults to 5.

    Returns:
        dict[str, Any]: A dictionary containing the generated upload URL and the file key.
    """
    filepath = file_utils.get_temp_file_path(folder=f'{folder}/{unique_id}/', filename=filename)

    expires_delta = timedelta(minutes=expires_delta_in_min)
    upload_url = await storage.generate_presigned_upload_url(file_key=filepath, is_private=is_private, expires_delta=expires_delta)

    return {'upload_url': upload_url, 'file_key': filepath}


async def verify_project_files(documents: list[Document]) -> list[Document]:
    for document in documents:
        file_properties = await storage.verify_blob(
            document.file_key,
            [
                # 'image/jpg',
                # 'image/jpeg',
                # 'image/png',
                # 'text/*',
                'application/pdf',
                # 'application/msword',
                # 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
                # 'application/epub+zip',
                'multipart/form-data',
            ],
        )
        document.size = file_properties.size
        document.created_at = date_utils.get_current_timestamp()
    return documents or []


async def remove_talent_resume(user_id: str, is_private: bool = True) -> dict[str, Any]:
    """
    Removes talent's resume from the profile and cleans it up on the blob storage.

    Args:
        - user_id: A unique identifier of the user.
        - is_private (bool, optional): A flag indicating whether the resume file is private. Defaults to True.

    Returns:
        dict[str, Any]: A dictionary containing the status message of the request.
    """

    try:
        talent_info = await core_service.read_one(Collections.TALENT_INFO, data_filter={'user_id': user_id}, options={'resume': 1})
        if 'resume' not in talent_info:
            return {'message': 'Resume doesn\'t exist'}

        await core_service.update_one(Collections.TALENT_INFO, data_filter={'user_id': user_id}, update={'$unset': {'resume': ''}}, upsert=False)
        await storage.remove_file(talent_info['resume']['file_key'], is_private)

    except Exception as error:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(error)) from error

    return {'message': 'Resume deleted successfully'}


async def remove_flextern_identity_verification(user_id: str, is_private: bool = True) -> dict[str, Any]:
    """
    Removes flextern talent's identity verification from the profile and cleans it up on the blob storage.

    Args:
        - user_id: A unique identifier of the user.
        - is_private (bool, optional): A flag indicating whether the resume file is private. Defaults to True.

    Returns:
        dict[str, Any]: A dictionary containing the status message of the request.
    """

    try:
        if await auth_manager.verify_flextern_talent_by_email(user_email=user_id):
            talent_info = await core_service.read_one(Collections.ADDITIONAL_INFO, data_filter={'user_id': user_id}, options={'identity_verification': 1})
            if 'identity_verification' not in talent_info:
                return {'message': 'Identity verification document doesn\'t exist'}

            await core_service.update_one(Collections.ADDITIONAL_INFO, data_filter={'user_id': user_id}, update={'$unset': {'identity_verification': ''}}, upsert=False)
            await storage.remove_file(talent_info['identity_verification']['file_key'], is_private)
        else:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, localization.EXCEPTION_ADDITION_DATA_NOT_FOUND)

    except Exception as error:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(error)) from error

    return {'message': 'Resume deleted successfully'}


async def get_sas_token_for_container(container_name: str = config.AZURE_PUBLIC_BLOB_CONTAINER_NAME, expires_delta: timedelta = timedelta(minutes=config.ACCESS_TOKEN_VALIDITY)) -> str:
    """
    Generates a SAS token for a container.

    Args:
        container_name (str): The name of the container.
        expires_delta (timedelta): The expiration time for the SAS token.

    Returns:
        str: The SAS token for the container.
    """
    storage_account_name = storage.get_storage_account_name()
    cache_key = f'{storage_account_name}:{container_name}'
    sas_token = redis_client.get(cache_key)
    if not sas_token:
        sas_token = await storage.get_container_sas_token(container_name, expires_delta)
        redis_client.set(cache_key, sas_token, ex=expires_delta - timedelta(minutes=5) if expires_delta > timedelta(minutes=5) else expires_delta)
    return sas_token
