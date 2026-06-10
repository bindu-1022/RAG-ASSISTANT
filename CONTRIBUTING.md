# Contributing to Enterprise RAG Dashboard

First off, thank you for considering contributing to the Enterprise RAG Dashboard! It's people like you that make open-source such a great community.

## 1. Where do I go from here?

If you've noticed a bug or have a feature request, make sure to check our [Issues](../../issues) to see if someone else has already created a ticket. If not, go ahead and [make one](../../issues/new)!

## 2. Fork & create a branch

If this is something you think you can fix, then [fork the repository](../../fork) and create a branch with a descriptive name.

A good branch name would be (where issue #325 is the ticket you're working on):

```sh
git checkout -b 325-add-new-embedding-model
```

## 3. Get the test suite running

Make sure you have a working local environment:

1. Clone your fork.
2. Install the backend requirements (`pip install -r backend/requirements.txt`) in a virtual environment.
3. Install the frontend requirements (`npm install` inside the `frontend` directory).

Run the tests to ensure everything is working before you begin:

```sh
# Run backend tests
cd backend
python -m pytest tests/ -v
```

## 4. Implement your fix or feature

At this point, you're ready to make your changes. Feel free to ask for help; everyone is a beginner at first.

## 5. Make a Pull Request

At this point, you should switch back to your master branch and make sure it's up to date with the main repository's master branch:

```sh
git remote add upstream git@github.com:your-username/RAG_Project.git
git fetch upstream
git checkout main
git rebase upstream/main
```

Then update your feature branch from your local copy of master, and push it!

```sh
git checkout 325-add-new-embedding-model
git rebase main
git push --set-upstream origin 325-add-new-embedding-model
```

Finally, go to GitHub and [make a Pull Request](../../pulls) with a clear description of the changes you've made.

## 6. Code Style Guidelines

- **Python**: Follow PEP 8 guidelines. We recommend using `black` for formatting.
- **JavaScript/React**: We use ESLint. Please ensure your code passes linting before submitting a PR.
- **Commits**: Write clear, concise commit messages.
