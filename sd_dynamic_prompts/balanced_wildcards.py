from __future__ import annotations

import dataclasses
import logging
from dataclasses import dataclass, field
from random import Random
from threading import RLock

from dynamicprompts.commands import WildcardCommand
from dynamicprompts.enums import SamplingMethod
from dynamicprompts.generators.randomprompt import RandomPromptGenerator
from dynamicprompts.samplers.random import RandomSampler
from dynamicprompts.samplers.utils import get_wildcard_not_found_fallback
from dynamicprompts.sampling_context import SamplingContext
from dynamicprompts.types import ResultGen
from dynamicprompts.wildcards.values import WildcardValues

logger = logging.getLogger(__name__)


@dataclass
class _BagState:
    """State for one wildcard file (or wildcard expression) and one namespace."""

    signature: tuple[tuple[str, float], ...]
    remaining_indices: list[int] = field(default_factory=list)
    last_value: str | None = None
    completed_cycles: int = 0


class BalancedWildcardHistory:
    """Keeps an independent shuffle bag for every wildcard path.

    Each wildcard item is selected once per cycle. The order remains random.
    Weighted wildcard lines still influence the order inside a cycle, but even a
    low-weight line is eventually selected once before the cycle is reset.
    """

    def __init__(self) -> None:
        self._states: dict[tuple[str, str], _BagState] = {}
        self._prompt_counts: dict[str, int] = {}
        self._lock = RLock()

    @staticmethod
    def _signature(values: WildcardValues) -> tuple[tuple[str, float], ...]:
        result: list[tuple[str, float]] = []
        for item in values:
            raw_weight = getattr(item, "weight", 1.0)
            try:
                weight = float(raw_weight)
            except (TypeError, ValueError):
                weight = 1.0
            result.append((str(item), weight))

        # WildcardManager can optionally return the same file in a freshly
        # shuffled order on every call. Canonicalising here prevents that UI
        # option from accidentally resetting the balanced history each time.
        result.sort(key=lambda entry: (entry[0], entry[1]))
        return tuple(result)

    @staticmethod
    def _weighted_choice(
        indices: list[int],
        signature: tuple[tuple[str, float], ...],
        rand: Random,
    ) -> int:
        weights = [max(signature[index][1], 0.0) for index in indices]
        if sum(weights) <= 0:
            return rand.choice(indices)
        return rand.choices(indices, weights=weights, k=1)[0]

    def begin_prompt(self, namespace: str, reset_interval: int = -1) -> None:
        """Prepare history for one generated image/prompt.

        ``-1`` keeps the normal shuffle-bag behaviour: each wildcard file resets
        independently only after all of its lines have been used. A positive
        value resets every wildcard state in this namespace after that many
        generated prompts.
        """
        try:
            interval = int(reset_interval)
        except (TypeError, ValueError):
            interval = -1

        with self._lock:
            count = self._prompt_counts.get(namespace, 0)
            if interval > 0 and count >= interval:
                keys = [key for key in self._states if key[0] == namespace]
                for key in keys:
                    del self._states[key]
                count = 0
                logger.info(
                    "Balanced wildcard history auto-reset for namespace '%s' "
                    "after %s generated prompt(s)",
                    namespace,
                    interval,
                )
            self._prompt_counts[namespace] = count + 1

    def reset_namespace(self, namespace: str) -> int:
        """Clear the states and image counter for one namespace."""
        with self._lock:
            keys = [key for key in self._states if key[0] == namespace]
            for key in keys:
                del self._states[key]
            self._prompt_counts.pop(namespace, None)
            return len(keys)

    def choose(
        self,
        namespace: str,
        wildcard_path: str,
        values: WildcardValues,
        rand: Random,
    ) -> str:
        signature = self._signature(values)
        if not signature:
            raise ValueError("Cannot choose from an empty wildcard collection")

        key = (namespace, wildcard_path)

        with self._lock:
            state = self._states.get(key)
            if state is None or state.signature != signature:
                # The first use, or the wildcard file changed while Forge was running.
                state = _BagState(signature=signature)
                self._states[key] = state

            if not state.remaining_indices:
                if state.last_value is not None:
                    state.completed_cycles += 1
                state.remaining_indices = list(range(len(signature)))

            candidates = state.remaining_indices

            # At a cycle boundary, avoid returning the exact same text twice in a
            # row when another value is available.
            if len(candidates) > 1 and state.last_value is not None:
                non_repeating = [
                    index
                    for index in candidates
                    if signature[index][0] != state.last_value
                ]
                if non_repeating:
                    candidates = non_repeating

            selected_index = self._weighted_choice(candidates, signature, rand)
            state.remaining_indices.remove(selected_index)
            selected_value = signature[selected_index][0]
            state.last_value = selected_value
            return selected_value

    def reset(self) -> int:
        """Clear every balanced wildcard history and return the number cleared."""
        with self._lock:
            count = len(self._states)
            self._states.clear()
            self._prompt_counts.clear()
            return count

    def state_count(self) -> int:
        with self._lock:
            return len(self._states)

    def prompt_counts(self) -> dict[str, int]:
        with self._lock:
            return dict(self._prompt_counts)


BALANCED_WILDCARD_HISTORY = BalancedWildcardHistory()


def reset_balanced_wildcard_history() -> str:
    count = BALANCED_WILDCARD_HISTORY.reset()
    logger.info("Balanced wildcard history reset (%s entries cleared)", count)
    return f"Balanced wildcard history reset: {count} file state(s) cleared."


def get_balanced_wildcard_status() -> str:
    return (
        "Balanced wildcard history: "
        f"{BALANCED_WILDCARD_HISTORY.state_count()} file state(s) currently stored. "
        f"Generated prompt counters: {BALANCED_WILDCARD_HISTORY.prompt_counts()}."
    )


class BalancedRandomSampler(RandomSampler):
    """Random sampler with a per-wildcard shuffle bag."""

    def __init__(
        self,
        history: BalancedWildcardHistory,
        namespace: str,
    ) -> None:
        super().__init__()
        self._history = history
        self._namespace = namespace

    def _get_wildcard(
        self,
        command: WildcardCommand,
        context: SamplingContext,
    ) -> ResultGen:
        wildcard_path = next(iter(context.sample_prompts(command.wildcard, 1))).text
        wildcard_context = context.with_variables(command.variables)
        values = wildcard_context.wildcard_manager.get_values(wildcard_path)

        if len(values) == 0:
            yield from get_wildcard_not_found_fallback(command, wildcard_context)
            return

        while True:
            value = self._history.choose(
                namespace=self._namespace,
                wildcard_path=wildcard_path,
                values=values,
                rand=wildcard_context.rand,
            )
            # If the selected line contains another wildcard, it is expanded here.
            # The nested wildcard receives its own independent bag keyed by path.
            yield from wildcard_context.sample_prompts(value, 1)


class BalancedRandomPromptGenerator(RandomPromptGenerator):
    """Drop-in RandomPromptGenerator that balances wildcard file selections."""

    def __init__(
        self,
        wildcard_manager=None,
        seed: int | None = None,
        unlink_seed_from_prompt: bool = False,
        ignore_whitespace: bool = False,
        parser_config=None,
        *,
        namespace: str = "positive",
        history: BalancedWildcardHistory = BALANCED_WILDCARD_HISTORY,
        reset_interval: int = -1,
    ) -> None:
        kwargs = {
            "wildcard_manager": wildcard_manager,
            "seed": seed,
            "unlink_seed_from_prompt": unlink_seed_from_prompt,
            "ignore_whitespace": ignore_whitespace,
        }
        if parser_config is not None:
            kwargs["parser_config"] = parser_config

        super().__init__(**kwargs)
        self._history = history
        self._namespace = namespace
        try:
            self._reset_interval = int(reset_interval)
        except (TypeError, ValueError):
            self._reset_interval = -1

        samplers = dict(self._context.samplers)
        samplers[SamplingMethod.RANDOM] = BalancedRandomSampler(
            history=history,
            namespace=namespace,
        )
        self._context = dataclasses.replace(self._context, samplers=samplers)


    def generate(
        self,
        template: str | None = None,
        num_images: int = 1,
        *,
        seeds: list[int] | int | None = None,
        **kwargs,
    ) -> list[str]:
        """Generate prompts while applying image-count based history resets."""
        if not template:
            template = ""

        if seeds is not None:
            if isinstance(seeds, int):
                seeds = [seeds]
            if len(seeds) == 1:
                seeds = seeds * num_images
            if len(seeds) != num_images:
                raise ValueError(f"Expected {num_images} seeds, but got {len(seeds)}")

        prompts: list[str] = []
        for index in range(num_images):
            self._history.begin_prompt(self._namespace, self._reset_interval)
            if seeds is not None:
                self._context.rand.seed(seeds[index])
            prompts.append(str(next(iter(self._context.sample_prompts(template, 1)))))
        return prompts
