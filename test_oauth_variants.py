"""Test different OAuth configurations."""

import asyncio
import httpx


TOKEN_URL = "https://localhost:9002/authorizationserver/oauth/token"
CLIENT_ID = "asm_client"
CLIENT_SECRET = "123"
USERNAME = "asagent-all"
PASSWORD = "123"


async def test_grant_type(grant_type: str, data: dict, description: str):
    """Test a specific OAuth grant type."""
    print(f"\n{'='*60}")
    print(f"Testing: {description}")
    print(f"{'='*60}")

    async with httpx.AsyncClient(verify=False) as client:
        response = await client.post(TOKEN_URL, data=data)

    print(f"URL: {TOKEN_URL}")
    print(f"Grant type: {grant_type}")
    print(f"Status: {response.status_code}")

    if response.status_code == 200:
        token_data = response.json()
        print(f"✓ SUCCESS!")
        print(f"  Access token: {token_data.get('access_token', '')[:30]}...")
        print(f"  Token type: {token_data.get('token_type')}")
        print(f"  Expires in: {token_data.get('expires_in')} seconds")
        if 'refresh_token' in token_data:
            print(f"  Refresh token: {token_data['refresh_token'][:30]}...")
        return token_data.get('access_token')
    else:
        print(f"✗ FAILED")
        print(f"  Response: {response.text[:300]}")
        return None


async def main():
    """Test different OAuth configurations."""
    import urllib3
    urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

    print("=" * 60)
    print("OAuth Configuration Tests")
    print("=" * 60)
    print(f"Token URL: {TOKEN_URL}")
    print(f"Client ID: {CLIENT_ID}")
    print(f"Username: {USERNAME}")

    token = None

    # Test 1: client_credentials
    token = await test_grant_type(
        "client_credentials",
        {
            "grant_type": "client_credentials",
            "client_id": CLIENT_ID,
            "client_secret": CLIENT_SECRET,
        },
        "Client Credentials Grant"
    )

    # Test 2: password grant
    token = await test_grant_type(
        "password",
        {
            "grant_type": "password",
            "client_id": CLIENT_ID,
            "client_secret": CLIENT_SECRET,
            "username": USERNAME,
            "password": PASSWORD,
        },
        "Password Grant (with client_id/secret in body)"
    )

    # Test 3: password grant with HTTP Basic auth
    print(f"\n{'='*60}")
    print(f"Testing: Password Grant (HTTP Basic auth)")
    print(f"{'='*60}")

    import base64
    auth_header = base64.b64encode(f"{CLIENT_ID}:{CLIENT_SECRET}".encode()).decode()

    async with httpx.AsyncClient(verify=False) as client:
        response = await client.post(
            TOKEN_URL,
            data={
                "grant_type": "password",
                "username": USERNAME,
                "password": PASSWORD,
            },
            headers={"Authorization": f"Basic {auth_header}"}
        )

    print(f"URL: {TOKEN_URL}")
    print(f"Using HTTP Basic authentication for client")
    print(f"Status: {response.status_code}")

    if response.status_code == 200:
        token_data = response.json()
        print(f"✓ SUCCESS!")
        print(f"  Access token: {token_data.get('access_token', '')[:30]}...")
        token = token_data.get('access_token')
    else:
        print(f"✗ FAILED")
        print(f"  Response: {response.text[:300]}")

    # Test 4: Try without client_id/secret (some servers allow this)
    await test_grant_type(
        "password (no client creds)",
        {
            "grant_type": "password",
            "username": USERNAME,
            "password": PASSWORD,
        },
        "Password Grant (no client credentials)"
    )

    # Test 5: Try with scope
    await test_grant_type(
        "password with scope",
        {
            "grant_type": "password",
            "client_id": CLIENT_ID,
            "client_secret": CLIENT_SECRET,
            "username": USERNAME,
            "password": PASSWORD,
            "scope": "basic",
        },
        "Password Grant (with scope=basic)"
    )

    # If we got a token, test it
    if token:
        print(f"\n{'='*60}")
        print(f"Testing access token against OCC API")
        print(f"{'='*60}")

        headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        }

        async with httpx.AsyncClient(verify=False) as client:
            # Try to get current cart
            url = "https://localhost:9002/occ/v2/apparel-uk/users/anonymous/carts/current"
            response = await client.get(url, headers=headers)
            print(f"GET {url}")
            print(f"Status: {response.status_code}")

            if response.status_code == 200:
                print(f"✓ Token works! Cart retrieved")
            elif response.status_code == 404:
                print(f"✓ Token works! No cart found (404)")
            else:
                print(f"✗ Token failed: {response.text[:200]}")


if __name__ == "__main__":
    asyncio.run(main())
