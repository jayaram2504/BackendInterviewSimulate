# Backend Engineering & RAG reference manual

## 1. REST API Design & Rate Limiting
A public REST API must handle consumer traffic constraints.
- **Rate Limiting Algorithms**:
  - *Token Bucket*: A bucket of capacity $C$ receives tokens at rate $r$ per second. Each request consumes one token. If empty, the request is rejected with HTTP 429 Too Many Requests.
  - *Leaky Bucket*: Requests enter a queue and are processed at a constant, steady rate. Prevents burst traffic but adds latency.
  - *Sliding Window Log*: Keeps a log of timestamps for each request. Memory intensive but highly accurate.
- **Distributed State**: To scale rate limiting across multiple instances, store the counter state in a distributed cache like Redis, leveraging `INCR` and `EXPIRE` commands atomically.
- **HTTP Response Headers**:
  - `X-RateLimit-Limit`: Maximum requests allowed in the period.
  - `X-RateLimit-Remaining`: Number of requests remaining in the current window.
  - `Retry-After`: Time in seconds to wait before making a new request.

## 2. Database Normalization & Index Tuning
- **Normalization Stages**:
  - *First Normal Form (1NF)*: Atomic attributes, no repeating groups, unique primary key.
  - *Second Normal Form (2NF)*: Meets 1NF, and eliminates partial dependencies (non-prime attributes must depend on the whole primary key, not a subset of a composite key).
  - *Third Normal Form (3NF)*: Meets 2NF, and eliminates transitive dependencies (non-prime attributes must depend only on the primary key, not on another non-prime attribute).
- **Index Types**:
  - *B-Tree Indexes*: Standard balanced tree index. Highly efficient for equality (`=`) and range queries (`>`, `<`).
  - *Hash Indexes*: O(1) lookups for equality but does not support range scans.
  - *Composite Indexes*: Multi-column index. Ordered left-to-right (the prefix rule). An index on `(last_name, first_name)` is usable for `last_name` alone, but not `first_name` alone.
- **Performance Diagnostics**: Use `EXPLAIN` or `EXPLAIN ANALYZE` in PostgreSQL/MySQL. Look for:
  - `Sequential Scan (Seq Scan)`: The database searches the entire table. Bad for large tables; indicates a missing index.
  - `Index Scan (Index Scan)`: The database uses the index to find the pointers directly. Fast.

## 3. System Design: Caching Patterns
- **Caching Patterns**:
  - *Cache-Aside (Lazy Loading)*: The application checks the cache. If missed, it queries the database, writes to the cache, and returns. Excellent for read-heavy workloads.
  - *Write-Through*: The application writes to the cache, which immediately writes to the database. Ensures cache consistency but adds write latency.
  - *Write-Behind (Write-Back)*: The application writes to the cache, and a background queue asynchronously writes to the database. Risk of data loss if the cache crashes before flushing.
- **Cache Eviction**:
  - *LRU (Least Recently Used)*: Discards the least recently accessed items first.
  - *LFU (Least Frequently Used)*: Tracks access frequency and discards lowest first.
  - *TTL (Time to Live)*: Hard expiry timestamp.

## 4. Python GC & Concurrency
- **Memory Management**: Python uses Reference Counting as its main deallocation engine. When an object's reference count drops to 0, it is immediately freed.
- **Generational Garbage Collection**: To resolve circular references (where A points to B and B points to A, keeping counts > 0), the cyclic GC runs periodically. It categorizes objects into three generations (Gen 0, 1, 2) based on survival rates.
- **Global Interpreter Lock (GIL)**: A mutex that protects access to Python objects, preventing multiple threads from executing Python bytecodes at once.
  - *I/O-Bound Workarounds*: The GIL is released during system calls (network, disk read/write) so `threading` works well.
  - *CPU-Bound Workarounds*: Use the `multiprocessing` module which spawns separate OS processes, each with its own Python interpreter, memory space, and GIL.
