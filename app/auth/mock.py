class MockTokenProvider:
    """Uses a static API key for local development. Only active when AZURE_AUTH_ENABLED=false."""

    def __init__(self, api_key: str):
        if not api_key:
            raise ValueError(
                "MOCK_UPSTREAM_API_KEY must be set when AZURE_AUTH_ENABLED=false"
            )
        self._api_key = api_key

    async def get_token(self) -> str:
        return self._api_key
