import asyncio
from gql import Client, gql
from gql.transport.aiohttp import AIOHTTPTransport

async def main():
    transport = AIOHTTPTransport(url="http://localhost:8000/graphql")
    client = Client(transport=transport)
    query = gql("""
        query {
          produks { id kodeSku namaProduk stok harga tersedia }
        }
    """)
    async with client as session:
        print(await session.execute(query))

asyncio.run(main())