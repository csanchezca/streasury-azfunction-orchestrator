from config.app_config import AppConfig
from office365.runtime.auth.client_credential import ClientCredential
from office365.sharepoint.client_context import ClientContext

app_config = AppConfig()


class SharePointRepository:
    """Repositorio para obtener el ClientContext autenticado de SharePoint.

    Esta clase encapsula la creación de las credenciales (ClientCredential) y del
    ClientContext usando los valores leídos desde config.app_config.AppConfig
    (client id, client secret y site url). Es responsable únicamente de exponer
    un ClientContext listo para ejecutar operaciones contra SharePoint.

    Uso:
        repo = SharePointRepository()
        ctx = repo.get_client_context()
    """

    def __init__(self):
        """Inicializa las credenciales y el ClientContext.

        Atributos:
            client_id (str): Client ID obtenido desde AppConfig.
            client_secret (str): Client secret obtenido desde AppConfig.
            site_url (str): URL del sitio de SharePoint.
            credentials (ClientCredential): Credenciales para autenticación.
            ctx (ClientContext): ClientContext autenticado para llamadas a SharePoint.

        Excepciones:
            Propaga excepciones que ocurran al crear ClientCredential o ClientContext.
        """
        self.client_id = app_config.CLIENT_ID
        self.client_secret = app_config.CLIENT_SECRET
        self.site_url = app_config.SITE_URL
        self.credentials = ClientCredential(self.client_id, self.client_secret)
        self.ctx = ClientContext(self.site_url).with_credentials(self.credentials)

    def get_client_context(self):
        """Devuelve el ClientContext autenticado.

        Returns:
            ClientContext: Contexto autenticado para usar en operaciones contra SharePoint.
        """
        return self.ctx
