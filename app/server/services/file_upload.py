import io
import uuid
from datetime import timedelta
from typing import Any, Union

import pandas as pd
from fastapi import HTTPException, status

from app.server.config import config
from app.server.database import core_data as core_service
from app.server.models.file_upload import Document, OrganizationBulkInvitationsFileKeys
from app.server.services import validations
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


async def get_bulk_upload_sample_csv(is_talent_upload: bool, token: dict[str, Any]) -> dict[str, Any]:
    """
    Get sample csv file for bulk upload.
    Accepts Client token.

    ### Args:
    - **is_talent_upload**: Whether the upload is for talents or not.
    - **token**: The token used for authentication.

    ### Returns:
    - **dict[str, Any]**: A dictionary containing the download url of the sample csv file.
    """
    await validations.check_client(token['user_id'])
    download_url = None
    if is_talent_upload and await storage.verify_blob('invitation_organisation_bulk_upload/sample_talent.csv', ['text/csv'], is_private=True):
        download_url = await storage.get_presigned_download_url(file_key='invitation_organisation_bulk_upload/sample_talent.csv', is_private=True)
    elif await storage.verify_blob('invitation_organisation_bulk_upload/sample_admin.csv', ['text/csv'], is_private=True):
        download_url = await storage.get_presigned_download_url(file_key='invitation_organisation_bulk_upload/sample_admin.csv', is_private=True)
    else:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='Sample csv file not found')
    return {'download_url': download_url}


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


# pylint: disable=too-many-branches
async def _download_and_parse_csv(file_key: str, is_private: bool = False, is_talent_upload: bool = False) -> pd.DataFrame:
    """Downloads CSV content from storage and parses it into a DataFrame."""
    try:
        csv_content_bytes = await storage.download_blob_content(file_key, is_private=is_private)
        csv_file_like_object = io.BytesIO(csv_content_bytes)
        df = pd.read_csv(csv_file_like_object)

        # Remove empty rows (rows where all values are NaN or empty strings)
        df = df.dropna(how='all')
        # Also remove rows where all non-numeric columns are empty strings
        string_columns = df.select_dtypes(include=['object']).columns
        if len(string_columns) > 0:
            df = df[~(df[string_columns].astype(str).str.strip() == '').all(axis=1)]

        # Check for maximum entries
        if len(df) > 100:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='CSV file cannot contain more than 100 entries')

        # Check for mandatory columns
        mandatory_columns = ['email']

        missing_columns = [col for col in mandatory_columns if not any(col.lower().replace(' ', '') in col_name.lower().replace(' ', '') for col_name in df.columns)]

        if missing_columns:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Missing mandatory columns: {', '.join(missing_columns)}")

        # Standardize column names to 'first_name', 'last_name', 'email', 'role'
        # This allows users to upload CSVs with columns like "First Name", "EMAIL", "Role", etc.
        column_rename_map = {}
        for col in df.columns:
            normalized_col = col.lower().replace(' ', '')  # Normalize to lowercase and remove spaces
            if normalized_col in ['firstname', 'first_name']:
                column_rename_map[col] = 'first_name'
            elif normalized_col in ['lastname', 'last_name']:
                column_rename_map[col] = 'last_name'
            elif normalized_col in ['email', 'e-mail', 'emailaddress']:  # 'e-mail' for hyphenated, 'emailaddress' for combined
                column_rename_map[col] = 'email'
            elif normalized_col == 'role':
                column_rename_map[col] = 'role'
            # else: column name remains as is if no mapping found

        if column_rename_map:
            df.rename(columns=column_rename_map, inplace=True)

        # Handle 'role' column based on is_talent_upload flag
        if is_talent_upload:
            # For talent uploads, the 'role' column is not expected from the CSV.
            # We create/overwrite it and assign the default talent role.
            df['role'] = enums.Role.FLEXTERN_TALENT.value
        else:
            # For client uploads, the 'role' column is expected from the CSV.
            if 'role' not in df.columns:
                raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail='Role column is required for client uploads')

        # Initialize errors column
        df['errors'] = [[] for _ in range(len(df))]

        return df
    except pd.errors.EmptyDataError:
        # Return an empty DataFrame with a reason column if the CSV is empty
        return pd.DataFrame(columns=['errors'])
    except pd.errors.ParserError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f'Invalid CSV format: {e}') from e
    except HTTPException:
        # Re-raise HTTP exceptions (like our custom 400 for missing columns)
        raise
    except Exception as e:
        # Log unexpected errors
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f'Failed to read or parse the uploaded file: {e}') from e


def _append_reason(existing_reason: str, new_reason: str) -> str:
    """Appends a new reason to an existing reason string, handling empty cases."""
    if pd.isna(existing_reason) or existing_reason.strip() == '':
        return new_reason

    return f'{existing_reason.strip()} {new_reason}'


def _validate_email_column(df: pd.DataFrame) -> pd.DataFrame:
    """Validates the 'email' column for presence and format."""
    if 'email' not in df.columns:
        # If email column is missing entirely, mark all rows as invalid.
        df['errors'] = df['errors'].apply(lambda x: x + [{'field': 'email', 'reason': 'Email column is missing.'}])
        return df

    # Convert to string and strip whitespace
    df['email'] = df['email'].astype(str).str.strip()

    # Initialize errors column if not exists
    if 'errors' not in df.columns:
        df['errors'] = [[] for _ in range(len(df))]

    # Condition 1: Email missing or empty
    email_missing = df['email'] == ''
    df.loc[email_missing, 'errors'] = df.loc[email_missing, 'errors'].apply(lambda x: x + [{'field': 'email', 'reason': 'Email is missing.'}])

    # Condition 2: Email Format Validation (only for non-missing emails)
    email_present = ~email_missing
    if email_present.any():
        email_regex = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        invalid_email_format = email_present & ~df['email'].str.match(email_regex, na=False)
        df.loc[invalid_email_format, 'errors'] = df.loc[invalid_email_format, 'errors'].apply(lambda x: x + [{'field': 'email', 'reason': 'Invalid email format.'}])
    return df


def _validate_name_column(df: pd.DataFrame, column_name: str, column_display_name: str) -> pd.DataFrame:
    """Validates a name column (e.g., 'first_name', 'last_name') for presence and character set."""

    # Initialize errors column if not exists
    if 'errors' not in df.columns:
        df['errors'] = [[] for _ in range(len(df))]

    # Create masks for NaN and non-NaN values in the original column
    is_na_mask = df[column_name].isna()
    is_not_na_mask = ~is_na_mask

    # Process only non-NaN values
    if is_not_na_mask.any():
        # Convert only non-NaN values to string and strip whitespace
        df.loc[is_not_na_mask, column_name] = df.loc[is_not_na_mask, column_name].astype(str).str.strip()

        name_regex = r"^[A-Za-z\s'-]+$"

        # Check a: Empty or just whitespace
        name_empty_on_not_na = is_not_na_mask & (df[column_name] == '')
        if name_empty_on_not_na.any():
            df.loc[name_empty_on_not_na, 'errors'] = df.loc[name_empty_on_not_na, 'errors'].apply(
                lambda x: x + [{'field': column_name, 'reason': f'{column_display_name} cannot be empty or just whitespace.'}]
            )

        # Check b: Invalid characters
        name_present_and_not_empty_on_not_na = is_not_na_mask & ~name_empty_on_not_na
        if name_present_and_not_empty_on_not_na.any():
            invalid_chars_mask = name_present_and_not_empty_on_not_na & ~df.loc[name_present_and_not_empty_on_not_na, column_name].str.match(name_regex, na=False)
            if invalid_chars_mask.any():
                df.loc[invalid_chars_mask, 'errors'] = df.loc[invalid_chars_mask, 'errors'].apply(
                    lambda x: x + [{'field': column_name, 'reason': f'{column_display_name} contains invalid characters.'}]
                )

    return df


def _validate_role_column(df: pd.DataFrame) -> pd.DataFrame:
    """Validates the 'role' column for presence and format."""
    if 'role' not in df.columns:
        df['errors'] = df['errors'].apply(lambda x: x + [{'field': 'role', 'reason': 'Role column is missing.'}])
    # Initialize errors column if not exists
    if 'errors' not in df.columns:
        df['errors'] = [[] for _ in range(len(df))]

    # Check for missing role values
    role_missing = df['role'].isna()
    if role_missing.any():
        df.loc[role_missing, 'errors'] = df.loc[role_missing, 'errors'].apply(lambda x: x + [{'field': 'role', 'reason': 'Role is required.'}])

    # Check for invalid role values
    valid_roles = {role.value for role in enums.Role}
    role_present = ~role_missing
    if role_present.any():
        invalid_role = role_present & ~df['role'].isin(valid_roles)
        df.loc[invalid_role, 'errors'] = df.loc[invalid_role, 'errors'].apply(
            lambda x: x + [{'field': 'role', 'reason': f'Invalid role value it should be in this format {enums.Role.DEPARTMENT_ADMIN.value} or {enums.Role.PROJECT_ADVISOR.value}'}]
        )
    return df


async def _check_active_invitations(df: pd.DataFrame) -> pd.DataFrame:
    """Checks for active invitations for potentially valid emails."""
    potentially_valid_invite_mask = (df['errors'].apply(len) == 0) & ('email' in df.columns) & (df['email'].astype(str).str.strip() != '')

    unique_emails_to_check = []
    if potentially_valid_invite_mask.any():
        unique_emails_to_check = df.loc[potentially_valid_invite_mask, 'email'].unique().tolist()
        unique_emails_to_check = [email for email in unique_emails_to_check if isinstance(email, str) and email.strip()]

    if not unique_emails_to_check:
        return df

    emails_with_active_invitations = set()
    current_time = date_utils.get_current_timestamp()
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

    # Apply error for active invitations
    active_invitation_mask = potentially_valid_invite_mask & df['email'].isin(emails_with_active_invitations)
    df.loc[active_invitation_mask, 'errors'] = df.loc[active_invitation_mask, 'errors'].apply(lambda x: x + [{'field': 'email', 'reason': 'Active invitation already exists.'}])

    return df


async def _check_existing_users(df: pd.DataFrame) -> pd.DataFrame:
    """Checks for existing users based on emails."""
    potentially_valid_user_mask = (df['errors'].apply(len) == 0) & ('email' in df.columns) & (df['email'].astype(str).str.strip() != '')

    unique_emails_to_check = []
    if potentially_valid_user_mask.any():
        unique_emails_to_check = df.loc[potentially_valid_user_mask, 'email'].unique().tolist()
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

    # Apply error for existing users
    existing_user_mask = potentially_valid_user_mask & df['email'].isin(emails_of_existing_users)
    df.loc[existing_user_mask, 'errors'] = df.loc[existing_user_mask, 'errors'].apply(lambda x: x + [{'field': 'email', 'reason': 'User already exists and has onboarded'}])

    return df


async def _process_invalid_rows(invalid_rows_df: pd.DataFrame, is_private_report: bool = False, org_slug_id: str = None, unique_id: str = None) -> Union[str, None]:
    """Handles the processing of invalid rows: generating and uploading CSV report with combined error messages."""
    if invalid_rows_df.empty:
        return None

    try:
        # Create a copy of the dataframe to avoid modifying the original
        report_df = invalid_rows_df.copy()

        # Combine all errors into a single string for each row
        report_df['error_message'] = report_df['errors'].apply(lambda errors: '; '.join([f"{error['field']}: {error['reason']}" for error in errors]))

        # Drop the errors array column as we've combined them into error_messages
        report_df = report_df.drop(columns=['errors'])

        # Generate CSV content
        invalid_csv_buffer = io.StringIO()
        report_df.to_csv(invalid_csv_buffer, index=False)
        invalid_csv_content_bytes = invalid_csv_buffer.getvalue().encode('utf-8')
        invalid_csv_buffer.close()

        # Generate unique file name for the report
        report_uuid = uuid.uuid4()
        invalid_file_key = f'invitation_organisation_bulk_upload/{org_slug_id}/{unique_id}/reports/bulk_upload_errors/{report_uuid}.csv'

        # Upload to Azure
        container_name = config.AZURE_PRIVATE_BLOB_CONTAINER_NAME if is_private_report else config.AZURE_PUBLIC_BLOB_CONTAINER_NAME
        await storage.upload_file_to_blob_storage(container_name=container_name, file_bytes=invalid_csv_content_bytes, blob_name=invalid_file_key, content_type='text/csv')

        return invalid_file_key

    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f'Failed to generate or upload the validation report: {e}') from e


# pylint: disable=too-many-locals
async def get_bulk_upload_validation(file_key: str, is_talent_upload: bool, token: dict[str, Any]) -> dict[str, Any]:
    """
    Validates rows in a bulk upload CSV file, generates a report for invalid rows.

    Args:
        file_key (str): The key of the uploaded CSV file in blob storage.
        is_talent_upload (bool): Whether the upload is for talents or not.

    Returns:
        dict[str, Any]: {
            'valid_rows': list[dict],
            'invalid_rows': list[dict],
            'invalid_rows_download_url': str | None,
            'org_bulk_file_id': str
        }
    """
    existing_client = await validations.check_client(token['user_id'])
    try:
        await storage.verify_blob(file_key, ['text/csv'], is_private=True)

        df = await _download_and_parse_csv(file_key, is_private=True, is_talent_upload=is_talent_upload)

        if df.empty:
            return {'valid_rows': [], 'invalid_rows': [], 'invalid_rows_download_url': None, 'org_bulk_file_id': None}

        # Initialize errors column
        df['errors'] = [[] for _ in range(len(df))]

        # Apply Validations
        df = _validate_email_column(df)
        df = _validate_name_column(df, 'first_name', 'first_name')
        df = _validate_name_column(df, 'last_name', 'last_name')

        if not is_talent_upload:
            df = _validate_role_column(df)  # For client uploads, the 'role' column is expected from the CSV.

        df['first_name'] = df['first_name'].fillna('').astype(str)
        df['last_name'] = df['last_name'].fillna('').astype(str)

        df = await _check_existing_users(df)
        df = await _check_active_invitations(df)

        # Separate Valid and Invalid Rows
        invalid_rows_mask = df['errors'].apply(len) > 0
        valid_rows_df = df[~invalid_rows_mask]
        invalid_rows_df = df[invalid_rows_mask]

        # Convert to dictionaries
        valid_rows = valid_rows_df.drop(columns=['errors'], errors='ignore').to_dict('records')
        invalid_rows = invalid_rows_df.to_dict('records')

        # Generate and upload error report if there are invalid rows
        invalid_rows_file_key = None
        invalid_rows_download_url = None
        if not invalid_rows_df.empty:
            invalid_rows_file_key = await _process_invalid_rows(invalid_rows_df, is_private_report=True, org_slug_id=existing_client['org_slug_id'], unique_id=token['user_id'])
            if invalid_rows_file_key:
                invalid_rows_download_url = await storage.get_presigned_download_url(file_key=invalid_rows_file_key, is_private=True, expires_delta=timedelta(hours=1))

        # Store in database
        org_bulk_file = OrganizationBulkInvitationsFileKeys(user_file_key=file_key, error_file_key=invalid_rows_file_key, user_id=token['user_id'], invalid_rows=invalid_rows, valid_rows=valid_rows)
        created_org_bulk_file = await core_service.create_one(Collections.ORGANIZATION_BULK_INVITATIONS_FILE_KEYS, data=org_bulk_file.model_dump(exclude_none=True))
        response_data = {'org_bulk_file_id': created_org_bulk_file['_id']}

        if invalid_rows:
            response_data['invalid_rows_download_url'] = invalid_rows_download_url
            response_data['invalid_rows_file_key'] = invalid_rows_file_key

        return response_data

    except HTTPException as http_exc:
        raise http_exc
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f'An unexpected error occurred during validation: {e}') from e


# flake8: noqa
async def get_bulk_upload_file_invalid_rows_paginated(bulk_file_key: str, page: int = 1, page_size: int = 10, token: dict[str, Any] = None) -> dict[str, Any]:
    """
    Get the bulk upload file invalid rows paginated.
    """
    await validations.check_client(token['user_id'])
    org_bulk_file = await core_service.read_one(Collections.ORGANIZATION_BULK_INVITATIONS_FILE_KEYS, data_filter={'user_file_key': bulk_file_key})

    if not org_bulk_file:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='Organization bulk file not found')

    if not org_bulk_file.get('invalid_rows'):
        return {'invalid_rows': [], 'total_pages': 0}

    if (page - 1) * page_size >= len(org_bulk_file['invalid_rows']):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='Page number is out of range')

    metadata = {'current_page': page, 'page_size': page_size, 'total_records': len(org_bulk_file['invalid_rows']), 'has_next_page': page * page_size < len(org_bulk_file['invalid_rows'])}

    return {'invalid_rows': org_bulk_file['invalid_rows'][page_size * (page - 1) : page_size * page], 'metadata': metadata}


# flake8: noqa
async def get_bulk_upload_file_valid_rows_paginated(bulk_file_key: str, page: int = 1, page_size: int = 10, token: dict[str, Any] = None) -> dict[str, Any]:
    """
    Get the bulk upload file valid rows paginated.
    """
    await validations.check_client(token['user_id'])
    org_bulk_file = await core_service.read_one(Collections.ORGANIZATION_BULK_INVITATIONS_FILE_KEYS, data_filter={'user_file_key': bulk_file_key})

    if not org_bulk_file:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='Organization bulk file not found')

    if not org_bulk_file.get('valid_rows'):
        return {'valid_rows': [], 'total_pages': 0}

    if (page - 1) * page_size >= len(org_bulk_file['valid_rows']):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='Page number is out of range')

    metadata = {'current_page': page, 'page_size': page_size, 'total_records': len(org_bulk_file['valid_rows']), 'has_next_page': page * page_size < len(org_bulk_file['valid_rows'])}

    return {'valid_rows': org_bulk_file['valid_rows'][page_size * (page - 1) : page_size * page], 'metadata': metadata}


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
        if await validations.verify_flextern_talent_by_email(user_email=user_id):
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
