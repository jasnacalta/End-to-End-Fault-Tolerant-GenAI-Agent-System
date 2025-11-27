import os
import requests
from github import Github

def get_review_from_openai(diff_content):
    """
    Sends the code diff to Azure OpenAI and gets a review.
    """
    endpoint = os.getenv("AZURE_OPENAI_ENDPOINT")
    api_key = os.getenv("AZURE_OPENAI_API_KEY")
    deployment = os.getenv("AZURE_OPENAI_DEPLOYMENT", "gpt-4o-mini")
    api_version = os.getenv("AZURE_OPENAI_API_VERSION", "2024-05-01-preview")

    if not endpoint or not api_key:
        return "Error: Azure OpenAI credentials are missing in GitHub Secrets."

    # Construct the API URL
    url = f"{endpoint.rstrip('/')}/openai/deployments/{deployment}/chat/completions?api-version={api_version}"
    
    headers = {
        "Content-Type": "application/json",
        "api-key": api_key
    }
    
    system_prompt = """You are an expert senior software engineer and code reviewer. 
    Your task is to analyze the provided code diff from a Pull Request.
    
    Focus on:
    1. Potential bugs or logic errors.
    2. Security vulnerabilities.
    3. Code style and best practices.
    4. Clarity and readability.

    Be concise, constructive, and encouraging. 
    If the code looks good, simply say "Looks good! You are hired 😉 " and mention one nice thing about it.
    Format your response in Markdown.
    """
    
    # Simple truncation to prevent hitting token limits with massive PRs
    if len(diff_content) > 15000:
        diff_content = diff_content[:15000] + "\n...(diff truncated due to size)..."

    body = {
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"Here is the code diff to review:\n\n{diff_content}"}
        ],
        "max_tokens": 800,
        "temperature": 0.7
    }

    try:
        response = requests.post(url, headers=headers, json=body)
        response.raise_for_status()
        return response.json()['choices'][0]['message']['content']
    except Exception as e:
        return f"Error generating review: {str(e)}"

def main():
    # 1. Read environment variables injected by GitHub Actions
    github_token = os.getenv("GITHUB_TOKEN")
    repo_name = os.getenv("GITHUB_REPOSITORY")
    pr_number = os.getenv("PR_NUMBER")

    if not github_token or not repo_name or not pr_number:
        print("Missing environment variables. Ensure this script is running in a GitHub Action.")
        return

    # 2. Connect to GitHub
    g = Github(github_token)
    repo = g.get_repo(repo_name)
    pr = repo.get_pull(int(pr_number))

    print(f"Processing PR #{pr_number}: {pr.title}")

    # 3. Get the Diff (the changes)
    # We use the GitHub API directly to fetch the diff content
    # This is more reliable than pr.diff_url for private repos or Actions
    print(f"Fetching diff for PR #{pr_number}...")
    diff_url = pr.url  # This is the API URL, e.g., https://api.github.com/repos/owner/repo/pulls/1
    
    headers = {
        "Authorization": f"token {github_token}",
        "Accept": "application/vnd.github.v3.diff" # Request the diff format
    }

    # Fetch the diff content using the GitHub API
    # so that the AI can read them
    diff_resp = requests.get(diff_url, headers=headers)
    diff_resp.raise_for_status()
    diff_content = diff_resp.text

    if not diff_content.strip():
        print("Diff is empty. Nothing to review.")
        return

    # 4. Ask AI for a review
    print("Sending diff to Azure OpenAI...")
    review_comment = get_review_from_openai(diff_content)

    # 5. Post the review as a comment on the PR
    print("Posting comment to GitHub...")
    pr.create_issue_comment(f"## 🤖 AI Code Review\n\n{review_comment}")
    print("Review posted successfully!")

if __name__ == "__main__":
    main()
