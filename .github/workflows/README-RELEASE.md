
# GitHub Action for Tag Release, CI, and CD  
Contains GitHub-action workflows to manage Tag releases, Continuous Integration, and Continuous Deployment.  

---

## **Highlights**

1. **GitHub Repository Integration**  
   - Dynamically maps the `target_repo` to its corresponding repository path.

2. **Rollout & Rollback Support**  
   - Roll-out releases - push new tags and creates a release.  
   - Roll-back releases - reverts to a prior version tag.

## **Quick Flow Snippet**

### **Dispatch & Release**

1. 🏷️ **Navigate to the "Actions" tab in the "Trumio-devops" GitHub repository.**  
2. 🖱️ **Select the "UAT Tag Dispatch & Release" workflow.**  
3. 📝 **Provide the required inputs as described below.**

| **Input Name**   | **Description**                          | **Type**   | **Options**                                                                                   |
|-------------------|------------------------------------------|------------|-----------------------------------------------------------------------------------------------|
| `target_repo`     | Target repository to release            | Choice     | frontend, admin-backend, admin-frontend, ai-assist, dashboard, infra, jobs, notification, payment, project, projectv2, user |
| `environment`     | Deployment environment                  | Choice     | uat, tru-uat                                                                                 |
| `branch`          | Target branch to push the tag           | Choice     | uat, dev-test                                                                                 |
| `version_type`    | Release version type                    | Choice     | patch, minor, major                                                                           |
| `release_type`    | Type of release                         | Choice     | roll-out, roll-back                                                                           |


4. ✅ **Click "Run workflow" to start the Tag Dispatch & Release process.**

---

#### CI and CD

5.  🚀 **These workflows are automatically triggered based on the tag release and completion of previous workflows.**

***


## Workflow Description

### 1. **UAT Tag Dispatch & Release Workflow**

This workflow automates the process of fetching the latest tag, incrementing or rolling back the tag based on inputs such as branch, version type, and release type, and then creating a GitHub release. It supports multiple repositories and environments, making it flexible for various deployment needs.

- **File:** `.github/workflows/uat-dispatch.yml`
- **Trigger:** `Manual (workflow_dispatch)`

---

#### **Inputs**

| **Input**       | **Description**                                         | **Options**                                      |
|------------------|---------------------------------------------------------|--------------------------------------------------|
| `target_repo`    | Target repository name                                  | `frontend`, `admin-backend`, `user`, etc.       |
| `environment`    | Deployment environment                                  | `uat`, `tru-uat`                                |
| `branch`         | Target branch to push the tag                           | `uat`, `dev-test`                               |
| `version_type`   | Type of version increment                               | `patch`, `minor`, `major`                       |
| `release_type`   | Type of release                                         | `roll-out`, `roll-back`                         |

---

### **Workflow Steps**

```mermaid
graph TD
    A[Start] --> B[Define Repository Mapping]
    B --> C[Checkout Repository]
    C --> D[Fetch Tags]
    D --> E[Get Latest Tags]
    E --> F{Release Type}
    F -->|Roll-out| G[Increment Version & Push Tag]
    F -->|Roll-back| H[Use Previous Tag]
    G --> I[Set Repository Variables]
    H --> I
    I --> J[ Create GitHub Release]
    J --> K[End]
```

### 2. CI Workflow
This workflow is triggered when a new release is published with the tag pattern `uat_v*`, `tru-uat_v*`. It performs the following tasks:

**File:** `.github/workflows/[Service_name]-ci.yml`

**Trigger:** `Release published (release.published)`

#### Steps:

```mermaid
graph TD
    A[Start] --> B[Checkout Repository]
    B --> C[Pick Tag from Repository Variable]
    C --> L{Release Type}
    L -->|Roll-out| D[Execute Roll-out Steps]
    L -->|Roll-back| N[Skipping Code Build ]
    D --> E[Set Up Docker Buildx]
    E --> G[ACR Environment Setup]
    G --> H[Docker Login]
    H --> I[Extract Docker Metadata]
    I --> J[Build Docker Image]
    J --> K[Push Docker Image to ACR]
    K --> O[End]
    N --> O


```

### 3. CD Workflow
This GitHub Action automates the Continuous Deployment (CD) process & it gets triggered after the successful completion of the CI workflow.

**File:** `.github/workflows/[Service_name]-cd.yml`

**Trigger:** `Workflow run completed - [Service_name]-ci`

#### Steps:

```mermaid
    graph TD
        A[Start] --> B[Checkout Repository]
        B --> C[Get SharePoint Access]
        C --> D[Set SharePoint File Name Based on Tag]
        D --> E[Download File from SharePoint]
        E --> F[Set Azure Environment]
        F --> G[Update Key Vault Secret]
        G --> H[Set ACR Environment]
        H --> I[Update Deployment YAML]
        I --> J[Deploy to AKS]
        J --> K[Docker Logout]
        K --> L[End]

```
