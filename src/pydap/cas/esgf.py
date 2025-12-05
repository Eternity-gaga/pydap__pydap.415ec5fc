from urllib.parse import quote_plus

from . import get_cookies


def setup_session(openid, password, username=None, check_url=None, session=
    None, verify=False):
    """
    A special call to get_cookies.setup_session that is tailored for
    ESGF credentials.

    username should only be necessary for a CEDA openid.
    """
    url = _uri(openid)(check_url) if check_url else _uri(openid)(openid)
    
    if isinstance(url, list):  # CEDA case
        url, _ = url
        return get_cookies.setup_session(
            url, password, username=username, session=session, verify=verify
        )
    else:
        return get_cookies.setup_session(
            url, password, session=session, verify=verify
        )


def _uri(openid):
    """
    Create ESGF authentication url.
    This function might be sensitive to a
    future evolution of the ESGF security.
    """

    def generate_url(dest_url):
        dest_node = _get_node(dest_url)

        try:
            url = (
                dest_node + "/esg-orp/j_spring_openid_security_check.htm?"
                "openid_identifier=" + quote_plus(openid)
            )
        except TypeError:
            raise UserWarning("OPENID not set. ESGF connection failed.")
        if _get_node(openid) == "https://ceda.ac.uk":
            return [url, None]
        else:
            return url

    return generate_url


def _get_node(url):
    return "/".join(url.split("/")[:3]).replace("http:", "https:")
