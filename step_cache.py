"""Feed the existing v11 decoder only unseen suffixes of a conversation."""
from copy import copy
from itertools import groupby

import torch

from model import CONTEXT, Decoder


class Conversations:
    """Each row owns a KV cache and the exact unpadded IDs it represents."""

    def __init__(self, weights, count, context=CONTEXT):
        self.decoder = Decoder(weights, torch.zeros(count, dtype=torch.long), context)
        self.context = context
        self.saved = [[] for _ in range(count)]
        self.left = [0] * count

    def _align(self, i, keep, pad):
        """Move only the usable prefix. Relative rotary positions do not change."""
        old = self.left[i]
        if keep and pad != old:
            for layer in self.decoder.cache:
                kv = layer[:, i]
                kv[..., pad:pad+keep, :].copy_(kv[..., old:old+keep, :].clone())
        self.left[i] = pad
        del self.saved[i][keep:]

    def _step(self, batch, width):
        # Equal-length suffixes on consecutive rows use the same matrix call.
        groups = groupby(enumerate(sorted(batch)), lambda pair: (pair[1]-pair[0], len(batch[pair[1]])))
        result = {}
        for (_, n), pairs in groups:
            rows = [i for _, i in pairs]
            view = copy(self.decoder)
            view.cache = self.decoder.cache[:, :, rows[0]:rows[-1]+1]
            view.padding = torch.tensor([self.left[i] for i in rows])
            view.offset = width - n
            if any(self.left[i]+len(self.saved[i]) != view.offset for i in rows):
                raise ValueError("Misaligned history")
            logits = view.step(torch.tensor([batch[i] for i in rows]))
            if not torch.isfinite(logits).all():
                raise ValueError("Non-finite logits")
            for i, values in zip(rows, logits, strict=True):
                self.saved[i].extend(batch[i])
                result[i] = values
        return result

    def prime(self, prefix):
        """The fixed original question and the 2L reply are common to all rows."""
        if any(self.saved):
            raise ValueError("Already primed")
        self._step({0: prefix}, len(prefix))
        kv = self.decoder.cache
        for i in range(1, len(self.saved)):
            kv[:, :, i, :, :len(prefix)].copy_(kv[:, :, 0, :, :len(prefix)])
            self.saved[i] = list(prefix)

    def prompt(self, prompts):
        width = max(map(len, prompts.values()))
        if width >= self.context:
            raise ValueError("No space for a reply")
        suffixes = {}
        for i, ids in prompts.items():
            prev = self.saved[i]
            keep = 0
            while keep < min(len(prev), len(ids)-1) and prev[keep] == ids[keep]:
                keep += 1
            self._align(i, keep, width-len(ids))
            suffixes[i] = ids[keep:]
        return self._step(suffixes, width)

    def advance(self, tokens):
        ends = {self.left[i]+len(self.saved[i]) for i in tokens}
        if len(ends) != 1:
            raise ValueError("Rows out of step")
        end = ends.pop()
        if end == self.context:
            # A longer prompt has finished. Only shift rows still generating.
            end = max(len(self.saved[i]) for i in tokens)
            for i in tokens:
                n = len(self.saved[i])
                self._align(i, n, end-n)
        if end >= self.context:
            raise ValueError("Context exhausted")
        return self._step({i: [token] for i, token in tokens.items()}, end+1)
