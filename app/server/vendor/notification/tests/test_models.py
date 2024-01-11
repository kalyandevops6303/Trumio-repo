from app.server.vendor.notification.models import AppInfo, AppNotificationCreate, BaseNotificationCreate, EmailInfo, EmailNotificationCreate, SMSInfo, User


def test_present_user_fields():
    user_fields = User.__fields__
    expected_fields = {'user_id', 'user_type'}
    actual_fields = set(user_fields.keys())
    assert actual_fields == expected_fields


def test_present_email_info_fields():
    email_info_fields = EmailInfo.__fields__
    expected_fields = {'subject', 'title', 'message', 'path', 'template_id'}
    actual_fields = set(email_info_fields.keys())
    assert actual_fields == expected_fields


def test_present_app_info_fields():
    app_info_fields = AppInfo.__fields__
    expected_fields = {'title', 'message', 'path'}
    actual_fields = set(app_info_fields.keys())
    assert actual_fields == expected_fields


def test_present_sms_info_fields():
    sms_info_fields = SMSInfo.__fields__
    expected_fields = {'title', 'message', 'path'}
    actual_fields = set(sms_info_fields.keys())
    assert actual_fields == expected_fields


def test_present_base_notification_fields():
    base_notification_fields = BaseNotificationCreate.__fields__
    expected_fields = {'priority', 'notification_type', 'email_info', 'app_info', 'sms_info', 'channels', 'context', 'reminder_days'}
    actual_fields = set(base_notification_fields.keys())
    assert actual_fields == expected_fields


def test_present_email_notification_fields():
    email_notification_fields = EmailNotificationCreate.__fields__

    expected_fields = {'priority', 'notification_type', 'subject', 'title', 'message', 'from_entity', 'to_entity', 'trigger_type', 'path', 'status', 'metadata'}
    actual_fields = set(email_notification_fields.keys())
    assert actual_fields == expected_fields


def test_present_app_notification_fields():
    app_notification_fields = AppNotificationCreate.__fields__

    expected_fields = {'topic', 'priority', 'notification_type', 'title', 'message', 'from_entity', 'to_entity', 'trigger_type', 'path', 'status', 'metadata'}
    actual_fields = set(app_notification_fields.keys())
    assert actual_fields == expected_fields
