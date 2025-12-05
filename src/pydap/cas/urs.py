from . import get_cookies


def setup_session(username, password, check_url=None, session=None, verify=True
    ):
    """
    A special call to get_cookies.setup_session that is tailored for
    URS EARTHDATA at NASA credentials.

    Parameters:
    ----------
    username: str
    password: str
    check_url: str, None (default)
    session: `requests.session`, None (default)
    verify: bool, True (default)

    Example Data Access and Authentification in:
    see `https://opendap.github.io/documentation/tutorials/`

    """
    # NASA URS EarthData specific authentication URL
    auth_url = 'https://urs.earthdata.nasa.gov'
    
    # If no check_url is provided, use the auth_url
    if check_url is None:
        check_url = auth_url
    
    # Call the underlying setup_session function with NASA-specific parameters
    return get_cookies.setup_session(
        username=username,
        password=password,
        auth_url=auth_url,
        check_url=check_url,
        session=session,
        verify=verify
    )
