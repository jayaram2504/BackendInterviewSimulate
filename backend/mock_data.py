# backend/mock_data.py

QUESTIONS = {
    "API Development": {
        "Junior": [
            {
                "id": "api_jr_1",
                "question": "Explain the key differences between the HTTP GET and POST methods. When and why would you use each?",
                "time_limit": 120, # seconds
                "rubrics": {
                    "accuracy": "Correctly states GET is for data retrieval (idempotent, safe) and POST is for data submission/creation (non-idempotent).",
                    "security": "Mentions GET parameters are in URL (visible in history/logs) while POST sends data in the request body.",
                    "caching": "Identifies that GET requests can be cached and bookmarked, whereas POST requests cannot."
                },
                "keywords": ["idempotent", "body", "url", "cache", "safe", "retrieving", "creating", "submission"]
            },
            {
                "id": "api_jr_2",
                "question": "What are HTTP Status Codes? Explain the purpose of the 2xx, 3xx, 4xx, and 5xx ranges with examples.",
                "time_limit": 120,
                "rubrics": {
                    "accuracy": "Correctly defines: 2xx (Success, e.g., 200 OK, 201 Created), 3xx (Redirection, e.g., 301, 302), 4xx (Client Error, e.g., 400 Bad Request, 404 Not Found), 5xx (Server Error, e.g., 500 Internal Error).",
                    "semantic_use": "Understands the distinction between a client-side error (4xx) and a server-side failure (5xx)."
                },
                "keywords": ["success", "redirect", "client error", "server error", "200", "404", "500", "authorization", "found"]
            },
            {
                "id": "api_jr_3",
                "question": "What is CORS (Cross-Origin Resource Sharing)? How do browsers and APIs negotiate cross-origin requests, and which HTTP headers are involved?",
                "time_limit": 120,
                "rubrics": {
                    "definition": "Explains CORS is a security mechanism enforced by browsers to restrict resources requested from another domain.",
                    "negotiation": "Mentions preflight options requests (OPTIONS HTTP method) sent by the browser before the actual request.",
                    "headers": "Identifies key CORS headers like Access-Control-Allow-Origin, Access-Control-Allow-Methods, and Access-Control-Allow-Headers."
                },
                "keywords": ["cross-origin", "cors", "options", "preflight", "access-control-allow-origin", "browser", "security", "headers"]
            }
        ],
        "Mid-Level": [
            {
                "id": "api_mid_1",
                "question": "How would you design a rate-limiting system for a public REST API? Mention the algorithms and headers you would use.",
                "time_limit": 180,
                "rubrics": {
                    "algorithms": "Mentions common algorithms like Token Bucket, Leaky Bucket, Fixed Window, or Sliding Window Log.",
                    "headers": "Specifies standard HTTP response headers for rate limiting: X-RateLimit-Limit, X-RateLimit-Remaining, and Retry-After.",
                    "architecture": "Identifies where the rate limiter sits (e.g., API Gateway, middleware, using Redis for distributed state)."
                },
                "keywords": ["token bucket", "leaky bucket", "sliding window", "redis", "headers", "ratelimit-remaining", "retry-after", "429", "gateway", "middleware"]
            },
            {
                "id": "api_mid_2",
                "question": "Explain the differences between REST, GraphQL, and gRPC. What are the trade-offs of each?",
                "time_limit": 240,
                "rubrics": {
                    "rest": "REST uses standard HTTP methods, easily cacheable, but suffers from over-fetching or under-fetching.",
                    "graphql": "GraphQL allows client-specified queries (solves over/under-fetching), is single-endpoint, but makes caching complex.",
                    "grpc": "gRPC uses HTTP/2, Protocol Buffers (protobuf) for binary serialization, strongly typed, low latency, ideal for microservices."
                },
                "keywords": ["over-fetching", "protobuf", "http/2", "binary", "schema", "query", "caching", "microservices", "latency", "under-fetching"]
            },
            {
                "id": "api_mid_3",
                "question": "Explain how JSON Web Tokens (JWT) work for stateless session authentication. What are the key components of a JWT, and how do you secure it against common vulnerabilities?",
                "time_limit": 180,
                "rubrics": {
                    "components": "Identifies the three parts of a JWT: Header, Payload, and Signature, separated by dots.",
                    "stateless": "Explains that the server doesn't store session state, but verifies the signature using a secret key.",
                    "security": "Discusses security practices: using HTTPS, storing tokens securely (e.g., HttpOnly cookies to prevent XSS), and handling token expiration/revocation."
                },
                "keywords": ["jwt", "header", "payload", "signature", "stateless", "secret key", "httponly", "xss", "expiration", "revocation"]
            }
        ],
        "Senior": [
            {
                "id": "api_sr_1",
                "question": "Design an API versioning strategy for an enterprise microservice system. How do you handle backward compatibility, client migration, and breaking changes?",
                "time_limit": 300,
                "rubrics": {
                    "versioning_types": "Discusses URL path versioning (/v1/), custom headers (Accept: application/vnd.company.v1+json), or query parameters.",
                    "compatibility": "Explains how to maintain backward compatibility (adding optional fields, keeping old endpoints alive) and handling deprecation policies.",
                    "deployment": "Mentions API Gateways routing versions, adapter layers, or contract testing to verify consumers don't break."
                },
                "keywords": ["backward compatibility", "header", "url versioning", "deprecation", "gateway", "routing", "breaking change", "contract testing", "sunset"]
            },
            {
                "id": "api_sr_2",
                "question": "Design an API Gateway architecture for an enterprise microservice system. What core responsibilities should the gateway handle, and how do you prevent it from becoming a single point of failure?",
                "time_limit": 300,
                "rubrics": {
                    "responsibilities": "Identifies core roles: routing, authentication/authorization, rate limiting, SSL termination, and request/response transformation.",
                    "resilience": "Discusses scaling the gateway layer horizontally behind a load balancer (e.g., NGINX, Kong) and implementing circuit breakers.",
                    "performance": "Mentions asynchronous non-blocking I/O architectures and distributed caching to maintain low latency."
                },
                "keywords": ["api gateway", "routing", "load balancer", "rate limiting", "ssl termination", "circuit breaker", "resilience", "non-blocking", "latency", "kong"]
            },
            {
                "id": "api_sr_3",
                "question": "How do you design an API endpoint to be idempotent, especially for operations like payment processing where network timeouts can occur? Walk through the design.",
                "time_limit": 300,
                "rubrics": {
                    "concept": "Explains that making multiple identical requests has the same effect as making a single request.",
                    "implementation": "Proposes using unique Idempotency Keys sent by the client, stored in a fast key-value store (e.g., Redis) with a lock.",
                    "edge_cases": "Discusses handling concurrent requests with the same key, returning the cached response for subsequent calls, and setting appropriate TTLs."
                },
                "keywords": ["idempotency key", "redis", "lock", "deduplication", "payment", "timeout", "ttl", "concurrent", "transaction"]
            }
        ]
    },
    "DBMS & SQL": {
        "Junior": [
            {
                "id": "db_jr_1",
                "question": "What is the difference between INNER JOIN and LEFT JOIN? Provide a short SQL query example for each.",
                "time_limit": 120,
                "rubrics": {
                    "inner_join": "Explains that INNER JOIN returns only records where there is a match in both tables.",
                    "left_join": "Explains that LEFT JOIN returns all records from the left table, and matching records from the right table, filling right table columns with NULL if no match exists.",
                    "syntax": "Writes syntactically correct SQL (SELECT, FROM, JOIN, ON)."
                },
                "keywords": ["inner join", "left join", "null", "match", "select", "from", "on", "records", "matching"]
            },
            {
                "id": "db_jr_2",
                "question": "What are primary keys and foreign keys? Why are they important in relational databases?",
                "time_limit": 120,
                "rubrics": {
                    "primary_key": "Defines primary key as a unique identifier for a row, which cannot contain NULL values.",
                    "foreign_key": "Defines foreign key as a column that links two tables together, enforcing referential integrity."
                },
                "keywords": ["unique", "identifier", "referential integrity", "relationship", "null", "link", "constraint"]
            },
            {
                "id": "db_jr_3",
                "question": "What is a database index? How does it speed up queries, and what are the potential write performance overheads of indexing?",
                "time_limit": 120,
                "rubrics": {
                    "mechanism": "Explains index acts as a lookup pointer (like a book index) to avoid scanning the entire table (sequential scan).",
                    "structure": "Mentions that indexes are typically structured as B-Trees in relational databases.",
                    "overhead": "Identifies that every index adds overhead to write operations (INSERT, UPDATE, DELETE) since the index structure must be updated."
                },
                "keywords": ["index", "b-tree", "lookup", "write overhead", "sequential scan", "pointer", "performance", "insert", "update"]
            }
        ],
        "Mid-Level": [
            {
                "id": "db_mid_1",
                "question": "Explain database normalization (1NF, 2NF, 3NF). Under what circumstances would you intentionally denormalize a database?",
                "time_limit": 180,
                "rubrics": {
                    "1nf": "1NF: Atomic values, unique column names, no repeating groups.",
                    "2nf": "2NF: Meets 1NF, and all non-key attributes are fully dependent on the primary key (eliminates partial dependencies).",
                    "3nf": "3NF: Meets 2NF, and no transitive dependencies (non-key columns depend only on the primary key).",
                    "denormalization": "Denormalization is used to improve read performance, reduce complex JOINs in analytics/reporting, or optimize high-throughput reads."
                },
                "keywords": ["atomic", "partial dependency", "transitive dependency", "redundancy", "join", "read performance", "olap", "indexes"]
            },
            {
                "id": "db_mid_2",
                "question": "What are database transactions? Explain the ACID properties with practical examples.",
                "time_limit": 180,
                "rubrics": {
                    "atomicity": "Atomicity: All-or-nothing execution (rollback if one fails).",
                    "consistency": "Consistency: Database state remains valid according to rules/constraints.",
                    "isolation": "Isolation: Transactions execute independently without interfering (concurrency control).",
                    "durability": "Durability: Changes are permanently written to disk once committed, even in a crash."
                },
                "keywords": ["acid", "atomicity", "consistency", "isolation", "durability", "commit", "rollback", "concurrency", "crash"]
            },
            {
                "id": "db_mid_3",
                "question": "Compare relational (SQL) and non-relational (NoSQL) databases. When and why would you choose a NoSQL database over a traditional SQL database?",
                "time_limit": 180,
                "rubrics": {
                    "differences": "Compares schema design (fixed schema in SQL vs dynamic/schema-less in NoSQL) and scaling (vertical scaling in SQL vs horizontal scaling in NoSQL).",
                    "nosql_types": "Identifies types of NoSQL: Document, Key-Value, Column-family, and Graph databases.",
                    "use_cases": "Suggests choosing NoSQL for rapid prototyping, unstructured data, high-throughput writes, or when distributed scaling is required."
                },
                "keywords": ["nosql", "relational", "schema-less", "document", "key-value", "horizontal scaling", "unstructured", "high-throughput", "mongodb", "cassandra"]
            }
        ],
        "Senior": [
            {
                "id": "db_sr_1",
                "question": "How do you diagnose and optimize a slow-running SQL query that scans millions of rows? Walk through your engineering process.",
                "time_limit": 300,
                "rubrics": {
                    "diagnosis": "Mentions tools like EXPLAIN/EXPLAIN ANALYZE to inspect execution plans (detecting Sequential Scans vs Index Scans).",
                    "indexing": "Discusses adding indexes (B-Tree, Hash, Composite/Covering indexes) and indexing strategies.",
                    "query_tuning": "Discusses query restructuring: avoiding SELECT *, removing leading wildcards in LIKE, optimizing subqueries into JOINs.",
                    "database_tuning": "Mentions database-level solutions: partitioning, materialized views, read replicas, or scaling hardware."
                },
                "keywords": ["explain analyze", "execution plan", "index scan", "sequential scan", "composite index", "covering index", "partitioning", "read replica", "materialized view"]
            },
            {
                "id": "db_sr_2",
                "question": "Design a database sharding strategy for a globally distributed platform. Discuss how you choose a shard key and manage cross-shard queries and re-sharding.",
                "time_limit": 300,
                "rubrics": {
                    "sharding_concept": "Defines sharding as horizontal partitioning of data across multiple database instances.",
                    "shard_key": "Discusses shard key selection (e.g., hash-based vs range-based) to ensure uniform data distribution and avoid hot spots.",
                    "challenges": "Addresses challenges like cross-shard joins, distributed transactions (two-phase commit), and the complexity of re-sharding when a shard fills up."
                },
                "keywords": ["sharding", "shard key", "horizontal partitioning", "distributed transactions", "hot spot", "re-sharding", "two-phase commit", "cross-shard join"]
            },
            {
                "id": "db_sr_3",
                "question": "What is database connection pooling? Why is it essential for high-throughput backend applications, and how do you configure its parameters (pool size, timeouts)?",
                "time_limit": 240,
                "rubrics": {
                    "concept": "Explains reusing active database connections instead of repeatedly opening and closing them, which is computationally expensive.",
                    "sizing": "Discusses configuring optimal pool size (balancing max database connection limits and CPU/memory constraints of the database server).",
                    "errors": "Mentions handling pool exhaustion, connection timeouts, and leak detection."
                },
                "keywords": ["connection pooling", "pool size", "timeout", "leak detection", "overhead", "tcp handshake", "pgbouncer", "hikaricp"]
            }
        ]
    },
    "System Design": {
        "Junior": [
            {
                "id": "sys_jr_1",
                "question": "What is the difference between horizontal and vertical scaling? When would you choose one over the other?",
                "time_limit": 120,
                "rubrics": {
                    "vertical": "Vertical scaling (scaling up) means adding more power (CPU, RAM) to an existing server. It has hardware limits and introduces a single point of failure.",
                    "horizontal": "Horizontal scaling (scaling out) means adding more machines/servers to the pool. It requires a load balancer and is highly available.",
                    "trade_offs": "Horizontal scaling is generally preferred for modern cloud architectures, while vertical scaling is simpler and works well for monolithic databases."
                },
                "keywords": ["scaling up", "scaling out", "cpu", "ram", "load balancer", "single point of failure", "redundancy", "cost", "cloud"]
            },
            {
                "id": "sys_jr_2",
                "question": "What is a Load Balancer? Describe its role in a high-availability architecture and explain at least three common routing algorithms (e.g., Round Robin).",
                "time_limit": 120,
                "rubrics": {
                    "role": "Explains that a load balancer distributes incoming network traffic across multiple backend servers to prevent overload and ensure uptime.",
                    "algorithms": "Correctly defines at least three routing algorithms (e.g., Round Robin, Least Connections, IP Hash, Weighted Round Robin).",
                    "health_checks": "Mentions that load balancers perform health checks to route traffic away from unhealthy servers."
                },
                "keywords": ["load balancer", "round robin", "least connections", "ip hash", "health check", "traffic distribution", "high availability", "routing"]
            },
            {
                "id": "sys_jr_3",
                "question": "How does the Domain Name System (DNS) work when resolving a domain name to an IP address? Briefly explain the hierarchy of servers involved.",
                "time_limit": 120,
                "rubrics": {
                    "hierarchy": "Mentions Root name servers, Top-Level Domain (TLD) servers (e.g., .com), and Authoritative name servers.",
                    "resolution": "Explains recursive resolution from the browser to local DNS resolvers and caching at various levels."
                },
                "keywords": ["dns", "ip address", "root name server", "tld", "authoritative", "resolver", "caching", "ttl", "domain"]
            }
        ],
        "Mid-Level": [
            {
                "id": "sys_mid_1",
                "question": "Design a caching strategy for a high-traffic web application. Discuss cache eviction, caching patterns, and cache issues.",
                "time_limit": 240,
                "rubrics": {
                    "patterns": "Discusses Cache-Aside, Write-Through, or Write-Behind caching patterns.",
                    "eviction": "Mentions cache eviction policies like LRU (Least Recently Used), LFU (Least Frequently Used), or TTL (Time to Live).",
                    "cache_issues": "Identifies issues like Cache Penetration, Cache Stampede (Thundering Herd), or Cache Breakdown, and how to prevent them."
                },
                "keywords": ["cache-aside", "write-through", "lru", "ttl", "cache stampede", "cache penetration", "redis", "memcached", "invalidation"]
            },
            {
                "id": "sys_mid_2",
                "question": "Explain how a Content Delivery Network (CDN) works. What types of assets should be cached, and what strategies can be used for cache invalidation?",
                "time_limit": 180,
                "rubrics": {
                    "mechanism": "Explains that CDNs use geographically distributed edge servers to cache content closer to users, reducing latency.",
                    "assets": "Identifies static assets (images, CSS, JS, videos) as ideal, but mentions dynamic content caching with edge rules.",
                    "invalidation": "Discusses invalidation strategies: TTL expiration, manual purge, and file versioning/cache busting (e.g., query params, hashed filenames)."
                },
                "keywords": ["cdn", "edge server", "latency", "static assets", "cache invalidation", "purge", "ttl", "cache busting"]
            },
            {
                "id": "sys_mid_3",
                "question": "What are the core differences between a message queue (point-to-point) and a publish-subscribe (pub-sub) messaging pattern? When would you use each?",
                "time_limit": 180,
                "rubrics": {
                    "point_to_point": "Explains that a message queue delivers each message to exactly one consumer (e.g., tasks queue).",
                    "pub_sub": "Explains that pub-sub broadcasts each message to all subscribed consumers/topics (e.g., event notification).",
                    "use_cases": "Gives appropriate examples for each (e.g., RabbitMQ for work queues, Kafka/SNS for event broadcasting)."
                },
                "keywords": ["message queue", "pub-sub", "broadcast", "consumer", "point-to-point", "topic", "subscriber", "kafka", "rabbitmq"]
            }
        ],
        "Senior": [
            {
                "id": "sys_sr_1",
                "question": "Design a highly available, real-time notification service that can handle 100,000 requests per second. Explain components, message brokers, and delivery guarantees.",
                "time_limit": 300,
                "rubrics": {
                    "ingestion_layer": "Proposes a load balancer and a stateless API gateway / ingestion service.",
                    "decoupling": "Uses a message broker or event streaming platform (Kafka, RabbitMQ, SQS) to buffer and queue requests.",
                    "workers": "Explains stateless consumer workers scaling horizontally to process notifications and interface with providers (APNS, FCM, SMS).",
                    "delivery": "Discusses 'at-least-once' vs 'exactly-once' delivery, deduplication, and handling failed messages via Dead Letter Queues (DLQ)."
                },
                "keywords": ["load balancer", "kafka", "rabbitmq", "dead letter queue", "dlq", "at-least-once", "idempotency", "workers", "push notifications", "redis"]
            },
            {
                "id": "sys_sr_2",
                "question": "Design a distributed unique ID generator (e.g., Twitter Snowflake) that can generate unique 64-bit IDs at scale. Explain the layout of the ID bits.",
                "time_limit": 300,
                "rubrics": {
                    "requirements": "Ensures generated IDs are unique, fit in 64 bits, and are roughly ordered by time (chronological).",
                    "bit_layout": "Explains the breakdown of the 64 bits: timestamp (e.g., 41 bits), datacenter/worker ID (e.g., 10 bits), and sequence number (e.g., 12 bits).",
                    "coordination": "Discusses avoiding centralized coordination bottlenecks, ensuring high availability, and handling clock drift."
                },
                "keywords": ["unique id", "snowflake", "64-bit", "timestamp", "worker id", "sequence number", "clock drift", "zookeeper", "distributed"]
            }
        ]
    },
    "Python & Backend": {
        "Junior": [
            {
                "id": "py_jr_1",
                "question": "What is the difference between lists and tuples in Python? When would you use a tuple instead of a list?",
                "time_limit": 120,
                "rubrics": {
                    "mutability": "Explains that lists are mutable (can be changed) and tuples are immutable (cannot be changed after creation).",
                    "syntax": "Mentions lists use square brackets `[]` while tuples use parentheses `()`.",
                    "performance_use": "Mentions tuples are slightly faster and consume less memory. Tuples can be used as dictionary keys (since they are hashable), unlike lists."
                },
                "keywords": ["mutable", "immutable", "brackets", "parentheses", "hashable", "dictionary key", "memory", "performance"]
            },
            {
                "id": "py_jr_2",
                "question": "Explain Python's dictionary implementation. What is the average time complexity of lookups, insertions, and deletions?",
                "time_limit": 120,
                "rubrics": {
                    "implementation": "Identifies that Python dictionaries are implemented using Hash Tables.",
                    "complexity": "States that the average-case time complexity for search, insert, and delete is O(1).",
                    "hash_collision": "Mentions how dictionaries handle collisions (open addressing/quadratic probing in Python)."
                },
                "keywords": ["hash table", "hash function", "o(1)", "average time", "collision", "key-value", "open addressing"]
            },
            {
                "id": "py_jr_3",
                "question": "What is a decorator in Python? Write a simple custom decorator that logs the execution time of a function.",
                "time_limit": 120,
                "rubrics": {
                    "definition": "Defines decorator as a function that takes another function as an argument, extends its behavior, and returns a new function.",
                    "implementation": "Writes correct wrapper syntax, including using `*args` and `**kwargs` to support any function arguments.",
                    "functools": "Mentions using `functools.wraps` to preserve the original function's metadata (docstring, name)."
                },
                "keywords": ["decorator", "wrapper", "*args", "**kwargs", "functools", "wraps", "logging", "execution time"]
            }
        ],
        "Mid-Level": [
            {
                "id": "py_mid_1",
                "question": "What is the Global Interpreter Lock (GIL) in Python? How does it affect concurrency, and how do you work around it?",
                "time_limit": 180,
                "rubrics": {
                    "definition": "Explains that the GIL is a mutex that protects access to Python objects, preventing multiple threads from executing Python bytecodes at once.",
                    "impact": "Identifies that GIL limits multi-threading for CPU-bound tasks, making it single-core, but does not block I/O-bound tasks.",
                    "workaround": "Suggests workarounds: using `multiprocessing` (multiple processes, separate memory/GIL), running external C/C++ extensions, or using alternative interpreters like PyPy/Jython."
                },
                "keywords": ["mutex", "bytecode", "cpu-bound", "i/o-bound", "multiprocessing", "threading", "cores", "concurrency"]
            },
            {
                "id": "py_mid_2",
                "question": "What are generators in Python, and how does the `yield` statement work? How do they optimize memory usage when processing large datasets?",
                "time_limit": 180,
                "rubrics": {
                    "yield": "Explains that `yield` pauses the function execution and returns a value to the caller, saving the state for the next iteration.",
                    "lazy_evaluation": "Defines lazy evaluation: values are generated on-the-fly one by one instead of loading the entire list into memory.",
                    "iterator": "Explains that generators implement the iterator protocol (supporting next() and loop integration)."
                },
                "keywords": ["generator", "yield", "lazy evaluation", "memory", "iterator", "next", "state", "large dataset"]
            },
            {
                "id": "py_mid_3",
                "question": "What is a context manager in Python? How do you implement one using either a class (dunder methods) or the contextlib decorator, and why are they used?",
                "time_limit": 180,
                "rubrics": {
                    "purpose": "Explains that context managers are used for resource management (ensuring setup and teardown, e.g., closing file/db connections).",
                    "class_implementation": "Mentions `__enter__` and `__exit__` dunder methods.",
                    "contextlib": "Mentions using the `@contextmanager` decorator with `yield` for a simpler generator-based implementation."
                },
                "keywords": ["context manager", "with statement", "__enter__", "__exit__", "contextlib", "resource management", "teardown"]
            }
        ],
        "Senior": [
            {
                "id": "py_sr_1",
                "question": "Explain memory management, reference counting, and garbage collection in Python. How do you find and resolve a memory leak in a production service?",
                "time_limit": 300,
                "rubrics": {
                    "ref_counting": "Explains that Python's primary memory management is reference counting (deallocating objects when ref count drops to 0).",
                    "garbage_collector": "Explains the Garbage Collector (GC) handles cyclic references using generational collection.",
                    "leak_detection": "Suggests tools like `tracemalloc`, `gc` module, `objgraph`, or APMs (e.g., Memory Profilers) to inspect memory growth.",
                    "resolution": "Mentions fixing reference cycles, cleaning up global variables, using weak references (`weakref`), and properly closing open file handles/database connections."
                },
                "keywords": ["reference counting", "garbage collection", "cyclic reference", "generational", "tracemalloc", "objgraph", "weakref", "memory leak"]
            },
            {
                "id": "py_sr_2",
                "question": "Explain Python's `asyncio` event loop model. How does cooperative multitasking differ from OS-level multithreading, and when would you use async/await over threads?",
                "time_limit": 300,
                "rubrics": {
                    "event_loop": "Explains that asyncio uses a single-threaded event loop that runs tasks concurrently by yielding control when waiting for I/O.",
                    "cooperative": "Defines cooperative multitasking: tasks must explicitly yield control (using await) compared to preemptive scheduling in threads.",
                    "trade_offs": "Discusses that async is highly efficient for large numbers of slow network connections, while threads are better for blocking OS-level/file I/O."
                },
                "keywords": ["asyncio", "event loop", "cooperative multitasking", "preemptive", "multithreading", "async", "await", "coroutine", "single-threaded"]
            }
        ]
    }
}

def get_questions_for_interview(role: str, difficulty: str, count: int = 3) -> list:
    """Retrieves a list of questions based on role and difficulty, selecting randomly."""
    import random
    role_questions = QUESTIONS.get(role, {})
    difficulty_questions = list(role_questions.get(difficulty, []))
    
    # Randomize the primary difficulty questions
    random.shuffle(difficulty_questions)
    
    if len(difficulty_questions) >= count:
        return difficulty_questions[:count]
        
    # Start with all available questions from the primary difficulty
    selected_qs = difficulty_questions
    
    # Gather other questions from the same role but other difficulties
    other_qs = []
    for diff, qs in role_questions.items():
        if diff != difficulty:
            other_qs.extend(qs)
            
    # Randomize the fallback questions
    random.shuffle(other_qs)
    
    # Fill remaining slots up to count
    needed = count - len(selected_qs)
    selected_qs.extend(other_qs[:needed])
    
    # Shuffle the final combined list so they appear in a random order
    random.shuffle(selected_qs)
    return selected_qs[:count]


def evaluate_answer_offline(question_id: str, user_answer: str, rubrics: dict = None, keywords: list = None) -> dict:
    """
    Evaluates the user's answer offline using keyword matching and basic heuristics.
    Supports dynamic rubrics and keywords for RAG-generated questions.
    """
    # Find question object if not provided dynamically
    if not rubrics or not keywords:
        question_obj = None
        for role, difficulties in QUESTIONS.items():
            for diff, qs in difficulties.items():
                for q in qs:
                    if q["id"] == question_id:
                        question_obj = q
                        break
                if question_obj:
                    break
            if question_obj:
                break
        
        if question_obj:
            rubrics = rubrics or question_obj.get("rubrics", {})
            keywords = keywords or question_obj.get("keywords", [])
            
    if not rubrics:
        rubrics = {"General": "The answer provides general context but needs technical depth."}
    if not keywords:
        keywords = []
    
    if not user_answer or user_answer.strip() == "" or user_answer == "Candidate did not submit an answer or timed out.":
        return {
            "score": 0,
            "accuracy": 0,
            "code_quality": 0,
            "optimization": 0,
            "communication": 0,
            "feedback": "Candidate did not submit an answer or timed out.",
            "rubric_assessment": {k.capitalize(): "Not demonstrated (No answer submitted)" for k in rubrics.keys()}
        }
    
    # Simple scoring logic
    user_answer_lower = user_answer.lower()
    matched_keywords = [kw for kw in keywords if kw in user_answer_lower]
    keyword_ratio = len(matched_keywords) / max(1, len(keywords))
    
    # Answer length check
    word_count = len(user_answer.split())
    length_bonus = min(15, word_count / 10)  # max 15 points for length/explanation
    
    # Calculate metric-specific scores (out of 100 max)
    # accuracy (40 points max)
    accuracy_score = int(min(40, (keyword_ratio * 30) + (length_bonus * 0.7)))
    # code_quality (20 points max) - look for code indicators
    has_code = "select" in user_answer_lower or "def " in user_answer_lower or "class" in user_answer_lower or "http" in user_answer_lower or "{" in user_answer
    code_score = int(min(20, (15 if has_code else 8) + (keyword_ratio * 5)))
    # optimization (20 points max)
    opt_keywords = ["index", "performance", "cache", "slow", "scale", "memory", "speed", "complexity", "o(", "limit"]
    matched_opts = [okw for okw in opt_keywords if okw in user_answer_lower]
    opt_score = int(min(20, (len(matched_opts) * 4) + (keyword_ratio * 5)))
    # communication (20 points max)
    comm_score = int(min(20, (10 if word_count > 40 else 5) + (length_bonus * 0.7)))
    
    total_score = accuracy_score + code_score + opt_score + comm_score
    
    # Generate structured feedback based on user performance in multiple categories
    accuracy_pct = accuracy_score * 2.5
    code_pct = code_score * 5.0
    opt_pct = opt_score * 5.0
    comm_pct = comm_score * 5.0

    acc_feed = ""
    if accuracy_pct >= 80:
        acc_feed = "Excellent conceptual accuracy. You covered all the core principles and details."
    elif accuracy_pct >= 50:
        acc_feed = "Good accuracy. You covered the main ideas but missed a few secondary technical details."
    else:
        acc_feed = "Low accuracy. Your response lacks accuracy or fails to address the key concepts."
    if matched_keywords:
        acc_feed += f" You correctly discussed: {', '.join(matched_keywords[:3])}."

    code_feed = ""
    if code_pct >= 80:
        code_feed = "Outstanding code quality. You successfully integrated correct SQL query structure, REST resource standards, or solid Python snippet logic."
    elif code_pct >= 50:
        code_feed = "Adequate code representation. You mentioned relevant keywords and code patterns, but could benefit from a complete syntax snippet."
    else:
        code_feed = "Lacks concrete code or implementation details. Try to write explicit Python/SQL blocks to back up your explanations."

    opt_feed = ""
    if opt_pct >= 80:
        opt_feed = "Great optimization awareness! You correctly identified performance implications, caching strategies, or execution complexity."
    elif opt_pct >= 50:
        opt_feed = "Mentioned basic scalability concepts, but could elaborate more on caching, database indexes, or algorithmic complexity."
    else:
        opt_feed = "Lacks focus on optimization or scalability constraints."
    missing_kws = [kw for kw in keywords if kw not in user_answer_lower]
    if missing_kws:
        opt_feed += f" Try to elaborate on: {', '.join(missing_kws[:3])}."

    comm_feed = ""
    if comm_pct >= 80:
        comm_feed = "Very articulate and well-structured response. Your explanation is comprehensive and professional."
    elif comm_pct >= 50:
        comm_feed = "Reasonably clear explanation, but structure could be improved to make the answer easier to digest."
    else:
        comm_feed = "Explanation is too brief or lacks clear structure. Use bullet points or step-by-step reasoning."

    feedback = f"""- **Accuracy Feedback**: {acc_feed}
- **Code Quality Feedback**: {code_feed}
- **Optimization Feedback**: {opt_feed}
- **Communication Feedback**: {comm_feed}"""
    
    # Build rubric assessment detail
    rubric_assessment = {}
    for key, desc in rubrics.items():
        # Match keywords in key
        key_matched = any(kw in user_answer_lower for kw in key.split("_"))
        rubric_assessment[key.capitalize()] = f"Demonstrated" if key_matched or keyword_ratio > 0.5 else f"Partially demonstrated. Focus: {desc}"
        
    return {
        "score": total_score,
        "accuracy": accuracy_score * 2.5, # scale to 100
        "code_quality": code_score * 5.0, # scale to 100
        "optimization": opt_score * 5.0, # scale to 100
        "communication": comm_score * 5.0, # scale to 100
        "feedback": feedback,
        "rubric_assessment": rubric_assessment
    }
