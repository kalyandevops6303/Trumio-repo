# Notification System

Date updated: 28-12-2023

Version: 1.0.0

Notifications to be integrated: [Notifications Sheet](https://docs.google.com/spreadsheets/d/1z9OBFSPTeA8-yCd8ZdK-TeXBOTCegnkMV_kJGtbXJow/edit#gid=1760754292)

# Pointers

- The notification will have an initial status as 'UNREAD', when the notification is clicked then the status will be changed to 'READ'

# Data Storage

### Collection names in mongo:

1. base_notifications (Configurations will be made here)
2. email_notifications
3. app_notifications

### **Flow of data**

base_notifications >> app_notifications

base_notifications >> email_notifications

### **Fields in Base Notifications**

- priority (Configurable)
- notification_type
- email_info
  - subject (Configurable)
  - title (Configurable)
  - message (Configurable)
  - path
  - template_id (Configurable)
- app_info
  - title (Configurable)
  - message (Configurable)
  - path
- sms_info
  - title (Configurable)
  - message (Configurable)
  - path
- channels [Email / App / Email + App] (Configurable)
- context (Configurable)
- reminder_days (Configurable) [Has effect only if it is automated]

### **Fields in Email Notifications** (Actual Data)

- priority
- notification_type
- subject
- title
- message
- from_entity (user_id, user_type)
- to_entity (user_id, user_type)
- trigger_type [Manual / Automated]
- path
- status [READ / UNREAD]
- metadata
  - e.g. project_id
  - e.g. bid_id
  - e.g. milestone_id
  - e.g. team_id
  - e.g. club_id

### **Fields in App Notifications** (Actual Data)

- topic
- priority
- notification_type
- title
- message
- from_entity (user_id, user_type)
- to_entity (user_id, user_type)
- trigger_type [Manual / Automated]
- path
- status [READ / UNREAD]
- metadata
  - e.g. project_id
  - e.g. bid_id
  - e.g. milestone_id
  - e.g. team_id
  - e.g. club_id

### Enumerations:

1. `TriggerType`:
   - Enumerates trigger types for notifications: `AUTOMATED` indicates automated triggers, while `MANUAL` indicates manual triggers.
2. `Entities`:
   - Enumerates different types of entities involved in the system: `TALENT` represents talent-related entities, `CLIENT` represents client-related entities, and `SYSTEM` represents system-related entities.
3. `NotificationStatus`:
   - Enumerates notification statuses: `READ` signifies notifications that have been read, while `UNREAD` signifies notifications that have not been read yet.

### User Models:

1. `User`:
   - Represents a user with the following attributes:
     - `user_id`: A string representing the user's unique identifier.
     - `user_type`: Enumerated type (`Entities`) representing the type of user (e.g., talent, client, system).

### Information Models:

1. `EmailInfo`:
   - Contains information for an email notification, including:
     - `subject`: The subject line of the email.
     - `title`: Title information.
     - `message`: Body content of the email.
     - `path`: Path or reference for the email.
2. `AppInfo`:
   - Contains information for an app notification, including:
     - `title`: Title information.
     - `message`: Body content of the app notification.
     - `path`: Path or reference for the app notification.
3. `SMSInfo`:
   - Contains information for an sms notification, including:
     - `title`: Title information.
     - `message`: Body content of the sms notification.
     - `path`: Path or reference for the sms notification.

### Notification Creation Models:

1. `BaseNotificationCreate`:
   - Base model for creating notifications, includes:
     - `priority`: Priority level of the notification.
     - `notification_type`: Type of the notification.
     - `email_info`: Information related to email notifications (of type `EmailInfo`).
     - `app_info`: Information related to app notifications (of type `AppInfo`).
     - `sms_info`: Information related to sms notifications (of type `SMSInfo`).
     - `channels`: List of channels for notification delivery.
     - `context`: Additional context or details for the notification.
     - `reminder_days`: Number of days for reminder notifications (default: 0).
2. `EmailNotificationCreate`:
   - Model for creating email notifications, includes:
     - Common fields from `BaseNotificationCreate`.
     - Specific email-related fields like `subject`, `title`, `message`, `from_entity` (sender), `to_entity` (recipient), `trigger_type`, `path`, `status`, and `metadata`.
3. `AppNotificationCreate`:
   - Model for creating app notifications, includes:
     - Common fields from `BaseNotificationCreate`.
     - Specific app-related fields like `topic`, `title`, `message`, `from_entity` (sender), `to_entity` (recipient), `trigger_type`, `path`, `status`, and `metadata`.

These models provide a structured way to define and manage different types of notifications, including their content, delivery channels, and associated entities, catering to both email and app-based notifications.

# Execution

The `Notification` class is a construct used for creating notification instances in a system. Here's a detailed description of the class and its attributes:

### Code Example

```python
# From one entity to other entities (user ids / emails)
notification = Notification(
	notification_type='PROJECT_INVITATION_REQUEST'
	from_entity_id='6486d59b430fa9b5b7c80a14',
	to_entity_ids=['64ba8043cbb7ca834372b058'],
    to_entity_emails=['tal999@yopmail.com'],
    # For creating paths and messages
	metadata={
		'project_id': '654e3d613fdefe9e3c8cbed6',
		'request_id': '654e41accdf8b9030ded2cd2',
		'project_name': 'Matter',
		'client_name': 'Alan Turing'
	}
)

# From system to entities (user ids / emails)
notification = Notification(
	notification_type='PROJECT_INVITATION_REQUEST'
	from_entity_id='',
	to_entity_ids=['64ba8043cbb7ca834372b058'],
    to_entity_emails=['tal999@yopmail.com'],
    # For creating paths and messages
	metadata={
		'project_id': '654e3d613fdefe9e3c8cbed6',
		'request_id': '654e41accdf8b9030ded2cd2',
		'project_name': 'Matter',
		'client_name': 'Alan Turing'
	}
)
```

### `Notification` Class Attributes:

1. `notification_type`:
   - Represents the unique type or category of the notification being created
2. `from_entity_id`:
   - Indicates the sender of the notification. If provided, it specifies the ID of the client or talent who initiated the notification. If empty, the system is assumed to be sending the notification
3. `to_entity_ids`:
   - Specifies the recipient(s) of the notification. It contains a list of IDs corresponding to clients or talents who will receive the notification
4. `metadata`:
   - Holds additional information required to construct paths and messages for the notification. It includes details related to the context of the notification
