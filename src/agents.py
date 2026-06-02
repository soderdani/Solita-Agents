import json
from typing import Any, Callable
from openai import OpenAI


class Memory:
    def __init__(self):
        self.messages = []

    def init(self, instructions: str):
        system_prompt = {"role": "system", "content": instructions}
        self.messages.insert(0, system_prompt)

    def add(self, message: dict):
        self.messages.append(message)


class Agent:
    def __init__(
        self,
        name: str,
        instructions: str,
        client: OpenAI,
        model: str,
        tool_schemas: list[dict] = None,
        tool_registry: dict[str, Callable[..., Any]] = None,
        memory: Memory = None,
    ):
        self.name = name
        self.instructions = instructions
        self.client = client
        self.model = model
        self.tool_schemas = tool_schemas or []
        self.tool_registry = tool_registry or {}
        self.memory = memory or Memory()

        self.memory.init(self.instructions)

    def _call_model(self):
        return self.client.chat.completions.create(
            model=self.model,
            messages=self.memory.messages,
            tools=self.tool_schemas or None,
        )

    def _call_tool(self, name: str, arguments: str) -> str:
        print(f"[tool] calling '{name}' with args: {arguments}")
        fn = self.tool_registry.get(name)
        if fn is None:
            print(
                f"[tool] '{name}' not found in registry: {list(self.tool_registry.keys())}"
            )
            return f"Error: tool '{name}' not found."

        try:
            args = json.loads(arguments)
            result = fn(**args)
            print(f"[tool] '{name}' returned: {result}")
            return json.dumps(result) if not isinstance(result, str) else result
        except Exception as e:
            print(f"[tool] '{name}' raised: {e}")
            return json.dumps({"error": str(e)})

    def run_agent(self, prompt: str) -> str:

        self.memory.add({"role": "user", "content": prompt})

        while True:
            response = self._call_model()
            msg = response.choices[0].message

            if msg.tool_calls:
                self.memory.add(msg.model_dump(exclude_none=True))

                for call in msg.tool_calls:
                    if call.type != "function":
                        continue

                    result = self._call_tool(
                        call.function.name, call.function.arguments
                    )

                    self.memory.add(
                        {
                            "role": "tool",
                            "tool_call_id": call.id,
                            "content": result,
                        },
                    )
                continue

            reply = msg.content or ""
            self.memory.add({"role": "assistant", "content": reply})

            return reply
