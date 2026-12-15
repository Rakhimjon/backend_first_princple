"""
Topic 02: Radix Tree / Trie Router from First Principles
A pure-Python implementation of high-performance tree-based routing.
"""

from typing import Any, Callable, Dict, Optional, Tuple


class RouteNode:
    def __init__(self, part: str = ""):
        self.part: str = part
        self.is_param: bool = part.startswith(":")
        self.param_name: str = part[1:] if self.is_param else ""
        
        # Exact string match children: e.g. "users" -> RouteNode
        self.children: Dict[str, "RouteNode"] = {}
        
        # Parameter child: e.g. ":id" -> RouteNode
        self.param_child: Optional["RouteNode"] = None
        
        # HTTP Methods mapped to handler functions: {"GET": handler, "POST": handler}
        self.handlers: Dict[str, Callable] = {}


class RadixRouter:
    def __init__(self):
        self.root = RouteNode()

    def _split_path(self, path: str):
        # Clean path: e.g. "/api/users/42/" -> ["api", "users", "42"]
        return [seg for seg in path.strip("/").split("/") if seg]

    def add(self, method: str, path: str, handler: Callable):
        """
        Inserts a route into the Radix Tree.
        Example: router.add("GET", "/users/:id/orders", get_user_orders)
        """
        segments = self._split_path(path)
        current = self.root

        for seg in segments:
            if seg.startswith(":"):
                if not current.param_child:
                    current.param_child = RouteNode(part=seg)
                current = current.param_child
            else:
                if seg not in current.children:
                    current.children[seg] = RouteNode(part=seg)
                current = current.children[seg]

        method = method.upper()
        current.handlers[method] = handler

    def resolve(self, method: str, path: str) -> Tuple[Optional[Callable], Dict[str, str], int]:
        """
        Resolves an incoming request path & method to its registered handler.
        Returns: (handler_func, params_dict, http_status_code)
        
        HTTP Status Codes:
        - 200: Successfully matched
        - 404: Path does not exist
        - 405: Path exists, but HTTP Method is not allowed
        """
        segments = self._split_path(path)
        current = self.root
        params: Dict[str, str] = {}

        for seg in segments:
            # 1. Try exact segment match first (e.g. "users")
            if seg in current.children:
                current = current.children[seg]
            # 2. If no exact match, fallback to parametric segment (e.g. ":id")
            elif current.param_child is not None:
                current = current.param_child
                params[current.param_name] = seg
            else:
                return None, {}, 404  # Not Found

        # If we reached here, the path exists! Check if method matches:
        method = method.upper()
        if method in current.handlers:
            return current.handlers[method], params, 200
        elif len(current.handlers) > 0:
            return None, {}, 405  # Method Not Allowed
        else:
            return None, {}, 404  # Node exists as intermediate prefix, but no handler


# --- Quick Self-Test Demonstration ---
if __name__ == "__main__":
    router = RadixRouter()

    # Register routes
    def list_users(): return "List of all users"
    def get_user(): return "User detail"
    def get_user_orders(): return "User orders"
    def create_user(): return "Create a new user"

    router.add("GET", "/users", list_users)
    router.add("POST", "/users", create_user)
    router.add("GET", "/users/:user_id", get_user)
    router.add("GET", "/users/:user_id/orders/:order_id", get_user_orders)

    test_paths = [
        ("GET", "/users"),
        ("POST", "/users"),
        ("DELETE", "/users"),                  # Should be 405
        ("GET", "/users/99"),                  # user_id = 99
        ("GET", "/users/99/orders/order-101"), # user_id = 99, order_id = order-101
        ("GET", "/non-existent"),              # Should be 404
    ]

    print("=== Radix Router Resolution Tests ===")
    for method, path in test_paths:
        handler, params, status = router.resolve(method, path)
        handler_name = handler.__name__ if handler else "None"
        print(f"[{method}] {path:<32} -> Status: {status} | Params: {params} | Handler: {handler_name}")
