
# FastAPI Backend Code Structure

Repository housing code for FastAPI backend

## **Code Structure**

Please follow the below mentioned directory structure

```yaml
.
├── .git
├── .env
├── .cz.toml
├── .flake8
├── .gitignore
├── .isort.cfg
├── .pre-commit-config.yaml
├── .pylintrc
├── .mypy.ini
├── docker-compose.yml
├── Dockerfile
├── README.md
├── requirements.txt
├── app/
│   ├── __init__.py
│   ├── response_schemas/
│   │   ├── __init__.py
│   │   └── example.json
│   └── server/
│       ├── config/
│       │   ├── __init__.py
│       │   └── config.py
│       ├── document/
│       │   ├── __init__.py
│       │   └── metadata.py
│       ├── encoder/
│       ├── handler/
│       ├── logger/
│       ├── middlewares/
│       ├── models/
│       ├── routes/
│       │   └── __init__.py
│       ├── services/
│       │   └── __init__.py
│       ├── static/
│       │   ├── __init__.py
│       │   ├── constants.py
│       │   └── enums.py
│       ├── templates/
│       │   ├── __init__.py
│       │   └── example.html
│       └── utils/
├── docs/
├── env/
└── tests/
```

## Setup environment variables

Create a new environment file .env and at it to the parent directory

> PORT=4000
>
> LOG_LEVEL=DEBUG
>
> JWT_SECRET=
>
> DOC_USERNAME=admin
>
> DOC_PASSWORD=admin
>
> MONGO_URI=mongodb://localhost:27017/test-dev
>
> AWS_REGION=ap-south-1
>
> AWS_ACCESS_ID=
>
> AWS_SECRET_KEY=
>
> AWS_STORAGE_BUCKET=
>
> AWS_S3_PRESIGNED_EXPIRATION=900
>
> EMAIL_SENDER=
>

## Using Pre-commit with Your GitHub Repository

Pre-commit is a useful tool that allows you to run various checks and tasks before each commit in your Git repository. This helps maintain a consistent codebase and ensures that certain checks are always performed, such as linting, formatting, and code quality analysis.

To use pre-commit with your GitHub repository, follow these steps:

### Step 1: Install Pre-commit

Using pip:

```bash
pip install pre-commit
```

Using homebrew:

```bash
brew install pre-commit
```

### Step 2: Install the git hook scripts

```bash
$ pre-commit install
pre-commit installed at .git/hooks/pre-commit
```

Install Commitzen

```bash
$ pre-commit install --hook-type commit-msg
pre-commit installed at .git/hooks/commit-msg
```

Commitzen requires the commit messages to be in particular format so please enter a commit message in the commitizen format.

> commit "feat": "Added auth apis"
>
> pattern: (?s)(build|ci|docs|feat|fix|perf|refactor|style|test|chore|revert|bump)(\(\S+\))?!?:( [^\n\r]+)((\n\n.*)|(\s*))?$
>

Now pre-commit will run automatically on git commit!

### Step 3: Commit and Push

Now, whenever you make a new commit, the pre-commit hooks will automatically run and check your code against the specified rules. If any issues are found, the commit will be aborted, allowing you to fix the problems before proceeding.

Commit your changes as usual and push them to your GitHub repository.
