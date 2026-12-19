"""Pick a spread of passages so a summary is not stuck on one page."""

from collections import OrderedDict

from backend.app.rag.types import Passage


def even_sample(items: list, limit: int) -> list:
    if limit <= 0 or not items:
        return []
    if len(items) <= limit:
        return list(items)
    if limit == 1:
        return [items[len(items) // 2]]
    last = len(items) - 1
    indexes: list[int] = []
    for step in range(limit):
        index = round(step * last / (limit - 1))
        if index not in indexes:
            indexes.append(index)
    if len(indexes) < limit:
        for index in range(len(items)):
            if index not in indexes:
                indexes.append(index)
            if len(indexes) == limit:
                break
        indexes.sort()
    return [items[index] for index in indexes]


def sample_passages(passages: list[Passage], limit: int) -> list[Passage]:
    groups: OrderedDict[str, list[Passage]] = OrderedDict()
    for passage in passages:
        groups.setdefault(passage.doc_id, []).append(passage)
    if not groups:
        return []
    per_document = max(1, limit // len(groups))
    picked: list[Passage] = []
    for bucket in groups.values():
        picked.extend(even_sample(bucket, min(per_document, len(bucket))))
    if len(picked) < limit:
        have = {passage.chunk_id for passage in picked}
        for passage in passages:
            if passage.chunk_id not in have:
                picked.append(passage)
                have.add(passage.chunk_id)
            if len(picked) >= limit:
                break
    return picked[:limit]
