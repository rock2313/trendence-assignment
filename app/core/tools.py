from typing import Callable, Dict, Any
import asyncio


class ToolRegistry:
    """Registry for managing tools (functions) that can be called by workflow nodes."""

    def __init__(self):
        self._tools: Dict[str, Callable] = {}

    def register(self, name: str, func: Callable):
        """Register a tool with a given name."""
        self._tools[name] = func
        return func

    def register_decorator(self, name: str):
        """Decorator for registering tools."""
        def decorator(func: Callable):
            self.register(name, func)
            return func
        return decorator

    def get(self, name: str) -> Callable:
        """Get a tool by name."""
        if name not in self._tools:
            raise ValueError(f"Tool '{name}' not found in registry")
        return self._tools[name]

    async def call(self, name: str, *args, **kwargs) -> Any:
        """Call a tool by name, supporting both sync and async functions."""
        tool = self.get(name)

        if asyncio.iscoroutinefunction(tool):
            return await tool(*args, **kwargs)
        else:
            return tool(*args, **kwargs)

    def list_tools(self) -> list[str]:
        """List all registered tool names."""
        return list(self._tools.keys())


# Global tool registry instance
tool_registry = ToolRegistry()
