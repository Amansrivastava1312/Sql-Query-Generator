# src/schema_graph_indexer.py
import pickle
from pathlib import Path
from collections import deque

import networkx as nx

from src.config import GRAPH_PATH


class SchemaGraphIndexer:
    """Store DB schema as a graph AND retrieve from it (tables=nodes, FKs=edges)."""

    def __init__(self, graph: nx.DiGraph = None):
        # accept a loaded graph (retrieval mode) or start fresh (build mode)
        self.graph = graph if graph is not None else nx.DiGraph()

    # ---------- BUILD ----------
    def index(self, schemas: dict):
        for table, info in schemas.items():
            self.graph.add_node(
                table,
                schema_text=info["schema_text"],
                primary_key=info.get("primary_key"),
                columns=info.get("columns", []),
            )
            print(f"Node added: {table}")

        for table, info in schemas.items():
            for fk in info.get("foreign_keys", []):
                self.graph.add_edge(
                    table,
                    fk["ref_table"],
                    from_column=fk["column"],
                    to_column=fk["ref_column"],
                )
                print(f"Edge added: {table}.{fk['column']} → "
                      f"{fk['ref_table']}.{fk['ref_column']}")

        self.print_connections()
        return self.graph

    def get_related_tables(self, table: str) -> list:
        if table not in self.graph:
            return []
        succ = list(self.graph.successors(table))
        pred = list(self.graph.predecessors(table))
        return list(set(succ + pred))

    def print_connections(self):
        print("\n" + "=" * 45)
        print(" NODAL CONNECTIONS (Schema Graph)")
        print("=" * 45)
        print(f"Total tables (nodes): {self.graph.number_of_nodes()}")
        print(f"Total relations (edges): {self.graph.number_of_edges()}\n")

        for src, dst, data in self.graph.edges(data=True):
            print(f"  [{src}] --({data['from_column']} → {data['to_column']})--> [{dst}]")

        print("\n Neighbour map:")
        for node in self.graph.nodes():
            neighbours = self.get_related_tables(node)
            print(f"  {node}: {neighbours if neighbours else 'no relations'}")
        print("=" * 45)

    # ---------- PERSISTENCE ----------
    def save(self, path: str = GRAPH_PATH):
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        with open(path, "wb") as f:
            pickle.dump(self.graph, f)
        print(f"💾 Graph saved → {path}")

    @staticmethod
    def load(path: str = GRAPH_PATH) -> nx.DiGraph:
        with open(path, "rb") as f:
            graph = pickle.load(f)
        print(f"📂 Graph loaded ← {path} "
              f"({graph.number_of_nodes()} nodes, {graph.number_of_edges()} edges)")
        return graph

    @classmethod
    def from_saved(cls, path: str = GRAPH_PATH):
        """Build an indexer from a saved graph → ready for retrieval."""
        return cls(graph=cls.load(path))

    # ---------- RETRIEVAL ----------
    def expand(self, seed_tables: list, hops: int = 1) -> set:
        """BFS outward (both directions) from seeds up to `hops`."""
        undirected = self.graph.to_undirected()   # joins go both ways
        visited = set()
        for seed in seed_tables:
            if seed not in undirected:
                continue
            queue = deque([(seed, 0)])
            while queue:
                node, depth = queue.popleft()
                if node in visited:
                    continue
                visited.add(node)
                if depth < hops:
                    for nbr in undirected.neighbors(node):
                        queue.append((nbr, depth + 1))
        return visited

    def get_join_paths(self, tables: set) -> list:
        """FK join conditions between tables WITHIN the set."""
        joins = []
        for src, dst, data in self.graph.edges(data=True):
            if src in tables and dst in tables:
                joins.append(f"{src}.{data['from_column']} = {dst}.{data['to_column']}")
        return joins

    def retrieve(self, seed_tables: list, hops: int = 1) -> str:
        """Expand seeds → collect schemas + join hints → prompt-ready context."""
        relevant = self.expand(seed_tables, hops=hops)

        schema_blocks = [self.graph.nodes[t].get("schema_text", "") for t in relevant]
        joins = self.get_join_paths(relevant)

        context = "\n\n".join(schema_blocks)
        if joins:
            context += "\n\nRELATIONSHIPS (use these for JOINs):\n"
            context += "\n".join(f"  - {j}" for j in joins)

        print(f"\n🌱 Seed tables : {seed_tables}")
        print(f"🔗 Expanded to : {sorted(relevant)}  ({len(relevant)} tables)")
        print(f"🧩 Join paths  : {joins}")
        return context