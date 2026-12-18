"""Bonus, après le MVP. Présente la recherche comme un outil MCP. pip install "mcp<2" """
from mcp.server.fastmcp import FastMCP
from rag import Recherche

mcp = FastMCP("textes-senegalais")
_r = None


@mcp.tool()
def search_documents(question: str, comparer: bool = False) -> list[dict]:
    """Cherche les articles de loi sénégalais utiles à une question.
    Mettre comparer à true pour obtenir aussi les anciens textes abrogés."""
    global _r
    if _r is None:
        import contextlib, sys
        with contextlib.redirect_stdout(sys.stderr):   # stdout est réservé au protocole MCP
            _r = Recherche()
    return _r.chercher(question, comparer)


if __name__ == "__main__":
    mcp.run()
