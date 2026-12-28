# ePosteck Sales Intelligence™ v1.0 pilot

Internal sales lead qualification for Thailand, starting with Google OIDC and an explicit staff allowlist. No real BCI information or credentials in this repository.

## Deployment
1. Deploy app.py from the GitHub repository to Streamlit Community Cloud.
2. Choose your actual app subdomain and register its /oauth2callback URI with your Google OAuth web client.
3. Copy secrets.example.toml into Streamlit Secrets (never commit real secrets). Replace placeholders, generate a strong random cookie secret and add the approved sales staff emails. Set the actual model API ID for your approved GPT model and API key. The app fails closed if Google login or allowlist is absent.
4. Authenticate with Google, then use official BCI LeadManager to sign in and export your scoped Thailand projects. Upload XLSX or CSV, confirm authorized usage, map columns if needed. The source website sign-in and the app sign-in are independent: no BCI password collection, no proxy scraping, no fake login.
5. To activate future live BCI integration, obtain the provider's API docs, supported delegated account authentication, exact routes/filters, pagination/limits and authorization to process subscription data through OpenAI. There is no verified live connector included yet. Never put a BCI username/password in this application.

## Ranking
Baseline using evidence: structural fit /45, floors /15, timing /25, contact availability /15. Missing structural information is not assumed to imply concrete/PT. Explicit inactive stage or unsupported steel frame limits score. GPT can adjust +/-15 only on reviewed rows, using user-added prompts and existing evidence. No score is a calibrated success probability. Geographic scope is strict on the country column; when absent, explicit Thailand-only export attestation is required. Subscription entitlement for imported files is attested, not independently checked. Review results before contact.
Session-only; no persistent storage, no emails sent. Dedicated contacts are excluded from GPT payload, but project descriptions may contain incidental personal information; remove it before uploading. Verify BCI contract and privacy obligations first.
Local run: pip install -r requirements.txt; copy secrets.example.toml to .streamlit/secrets.toml and configure localhost redirect; streamlit run app.py.
Tests: python -m unittest discover -v
