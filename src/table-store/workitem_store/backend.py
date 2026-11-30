"""Two interchangeable table backends with the SAME documented semantics.

AzureTables wraps the real Azure Table Storage service (azure-data-tables, Microsoft Entra auth, no account keys).
FakeTables is an in-memory model of the documented rules, used ONLY by offline tests; it is not evidence about Azure.
Live behaviour is shown by the Episode 10 captures, which run against the real service.

Documented rules modelled (https://learn.microsoft.com/rest/api/storageservices/performing-entity-group-transactions):
- an entity group transaction: every entity has the SAME PartitionKey, at most 100 operations, at most 4 MiB payload,
  and each entity appears at most once;
- it succeeds or fails as a whole;
- an update/delete with an ETag (If-Match) fails with 412 when the entity changed since it was read;
- inserting an entity that already exists fails with 409.
"""
from __future__ import annotations

import copy
import itertools
import json
from dataclasses import dataclass


class PreconditionFailed(Exception):
    """412: the ETag no longer matches (someone else changed the entity)."""


class AlreadyExists(Exception):
    """409: insert of an entity that already exists."""


class NotSupported(Exception):
    """The service (or SDK) refused the request shape, e.g. a transaction across partitions."""


@dataclass(frozen=True)
class Op:
    kind: str                 # "create" | "replace" | "delete"
    entity: dict              # must contain PartitionKey and RowKey
    etag: str | None = None   # replace/delete: If-Match ETag (None = create)


class FakeTables:
    MAX_OPS = 100
    MAX_BYTES = 4 * 1024 * 1024

    def __init__(self):
        self.rows: dict[tuple[str, str], tuple[dict, str]] = {}
        self._etags = itertools.count(1)

    def _etag(self) -> str:
        return f'W/"fake-{next(self._etags)}"'

    def get(self, pk: str, rk: str) -> tuple[dict, str] | None:
        hit = self.rows.get((pk, rk))
        return (copy.deepcopy(hit[0]), hit[1]) if hit else None

    def query_prefix(self, pk: str, prefix: str) -> list[tuple[dict, str]]:
        return [(copy.deepcopy(e), t) for (p, r), (e, t) in sorted(self.rows.items()) if p == pk and r.startswith(prefix)]

    def transact(self, ops: list[Op]) -> None:
        if not ops:
            return
        if len({o.entity["PartitionKey"] for o in ops}) != 1:
            raise NotSupported("entity group transactions require one PartitionKey")
        if len(ops) > self.MAX_OPS or len(json.dumps([o.entity for o in ops])) > self.MAX_BYTES:
            raise NotSupported("transaction too large")
        if len({o.entity["RowKey"] for o in ops}) != len(ops):
            raise NotSupported("an entity can appear only once in a transaction")
        staged = dict(self.rows)
        for o in ops:
            key = (o.entity["PartitionKey"], o.entity["RowKey"])
            cur = staged.get(key)
            if o.kind == "create":
                if cur:
                    raise AlreadyExists(key[1])
                staged[key] = (copy.deepcopy(o.entity), self._etag())
            elif o.kind in ("replace", "delete"):
                if not cur or (o.etag is not None and cur[1] != o.etag):
                    raise PreconditionFailed(key[1])
                if o.kind == "replace":
                    staged[key] = (copy.deepcopy(o.entity), self._etag())
                else:
                    del staged[key]
            else:
                raise ValueError(o.kind)
        self.rows = staged            # all or nothing

    def delete(self, pk: str, rk: str, etag: str) -> None:
        self.transact([Op("delete", {"PartitionKey": pk, "RowKey": rk}, etag)])


class AzureTables:
    """The real service. Credential: azure-identity (e.g. AzureCliCredential); the storage account has shared keys disabled."""

    def __init__(self, endpoint: str, table: str, credential):
        from azure.data.tables import TableClient
        self.client = TableClient(endpoint=endpoint, table_name=table, credential=credential)

    @staticmethod
    def _plain(entity) -> dict:
        return {k: v for k, v in dict(entity).items()}

    def get(self, pk: str, rk: str):
        from azure.core.exceptions import ResourceNotFoundError
        try:
            e = self.client.get_entity(partition_key=pk, row_key=rk)
        except ResourceNotFoundError:
            return None
        return self._plain(e), e.metadata["etag"]

    def query_prefix(self, pk: str, prefix: str):
        hi = prefix[:-1] + chr(ord(prefix[-1]) + 1)
        flt = "PartitionKey eq @pk and RowKey ge @lo and RowKey lt @hi"
        return [(self._plain(e), e.metadata["etag"]) for e in
                self.client.query_entities(flt, parameters={"pk": pk, "lo": prefix, "hi": hi})]

    def transact(self, ops: list[Op]) -> None:
        from azure.core import MatchConditions
        from azure.core.exceptions import HttpResponseError
        from azure.data.tables import TableTransactionError, UpdateMode
        batch = []
        for o in ops:
            if o.kind == "create":
                batch.append(("create", o.entity))
            elif o.kind == "replace":
                batch.append(("update", o.entity, {"mode": UpdateMode.REPLACE, "etag": o.etag,
                                                   "match_condition": MatchConditions.IfNotModified}))
            elif o.kind == "delete":
                batch.append(("delete", o.entity, {"etag": o.etag, "match_condition": MatchConditions.IfNotModified}))
        try:
            self.client.submit_transaction(batch)
        except TableTransactionError as e:
            code = getattr(e, "error_code", None) or ""
            text = str(e)
            if "UpdateConditionNotSatisfied" in (code + text) or getattr(e, "status_code", None) == 412:
                raise PreconditionFailed(code or "412") from None
            if "EntityAlreadyExists" in (code + text) or getattr(e, "status_code", None) == 409:
                raise AlreadyExists(code or "409") from None
            raise NotSupported(f"{code}: {text[:200]}") from None
        except ValueError as e:              # the SDK refuses mixed partitions before sending anything
            raise NotSupported(f"SDK: {e}") from None
        except HttpResponseError as e:
            raise NotSupported(f"{e.status_code} {getattr(e, 'error_code', '')}") from None

    def delete(self, pk: str, rk: str, etag: str) -> None:
        from azure.core import MatchConditions
        from azure.core.exceptions import HttpResponseError
        try:
            self.client.delete_entity(partition_key=pk, row_key=rk, etag=etag, match_condition=MatchConditions.IfNotModified)
        except HttpResponseError as e:
            if e.status_code == 412:
                raise PreconditionFailed("412") from None
            raise
