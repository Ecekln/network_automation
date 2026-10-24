import asyncio
from typing import Any

from pysnmp.hlapi.v3arch.asyncio import (
    CommunityData,
    ContextData,
    ObjectIdentity,
    ObjectType,
    SnmpEngine,
    UdpTransportTarget,
    get_cmd,
    walk_cmd,
)


class SNMPError(Exception):
    """SNMP işlemlerinde oluşan hatalar."""


class SNMPClient:
    def __init__(
        self,
        ip: str,
        community: str = "public",
        port: int = 161,
        timeout: int = 2,
        retries: int = 1,
    ) -> None:
        self.ip = ip
        self.community = community
        self.port = port
        self.timeout = timeout
        self.retries = retries

    async def get_async(self, oid: str) -> str:
        transport = await UdpTransportTarget.create(
            (self.ip, self.port),
            timeout=self.timeout,
            retries=self.retries,
        )

        error_indication, error_status, error_index, var_binds = await get_cmd(
            SnmpEngine(),
            CommunityData(self.community, mpModel=1),
            transport,
            ContextData(),
            ObjectType(ObjectIdentity(oid)),
        )

        if error_indication:
            raise SNMPError(
                f"{self.ip} SNMP GET bağlantı hatası: {error_indication}"
            )

        if error_status:
            failed_oid = oid

            if error_index and var_binds:
                position = int(error_index) - 1

                if 0 <= position < len(var_binds):
                    failed_oid = var_binds[position][0].prettyPrint()

            raise SNMPError(
                f"{self.ip} SNMP GET protokol hatası: "
                f"{error_status.prettyPrint()} - OID: {failed_oid}"
            )

        if not var_binds:
            raise SNMPError(
                f"{self.ip} cihazından {oid} OID'si için veri dönmedi."
            )

        return var_binds[0][1].prettyPrint()

    async def walk_async(self, oid: str) -> list[dict[str, Any]]:
        transport = await UdpTransportTarget.create(
            (self.ip, self.port),
            timeout=self.timeout,
            retries=self.retries,
        )

        results: list[dict[str, Any]] = []

        async for (
            error_indication,
            error_status,
            error_index,
            var_binds,
        ) in walk_cmd(
            SnmpEngine(),
            CommunityData(self.community, mpModel=1),
            transport,
            ContextData(),
            ObjectType(ObjectIdentity(oid)),
            lexicographicMode=False,
        ):
            if error_indication:
                raise SNMPError(
                    f"{self.ip} SNMP WALK bağlantı hatası: "
                    f"{error_indication}"
                )

            if error_status:
                raise SNMPError(
                    f"{self.ip} SNMP WALK protokol hatası: "
                    f"{error_status.prettyPrint()}"
                )

            for name, value in var_binds:
                full_oid = name.prettyPrint()

                results.append(
                    {
                        "oid": full_oid,
                        "index": self._extract_index(full_oid, oid),
                        "value": value.prettyPrint(),
                    }
                )

        return results

    def get(self, oid: str) -> str:
        return asyncio.run(self.get_async(oid))

    def walk(self, oid: str) -> list[dict[str, Any]]:
        return asyncio.run(self.walk_async(oid))

    @staticmethod
    def _extract_index(full_oid: str, base_oid: str) -> int | None:
        del base_oid

        last_part = full_oid.rstrip(".").split(".")[-1]

        try:
            return int(last_part)
        except ValueError:
            return None

