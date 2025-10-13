# Apache Spark

[Apache Spark](https://spark.apache.org/) is a unified computing engine and a set of libraries for parallel data processing on computer clusters:

- Spark supports multiple widely used programming languages (Python, Java, Scala, and R), includes [libraries](https://spark-packages.org/) for diverse tasks ranging from SQL to streaming and machine learning, and runs anywhere from a laptop to a cluster of thousands of servers.
- Data is expensive to move so Spark focuses on performing computations over the data, no matter where it resides.
- Spark managing and coordinating the execution of tasks on data across a cluster of computers

Links:

1. News and releases - <https://spark.apache.org/news/>
2. Source code - <https://github.com/apache/spark>
3. Issues tracker - <https://issues.apache.org/jira/projects/SPARK/issues/>

## Spark’s Basic Architecture

![spark-architecture](images/spark-architecture.png)

### Spark Applications

![spark-applications](images/spark-applications.png)

Spark Applications consist of a driver process and a set of executor processes. Spark Application controlled through a driver process called the SparkSession.

1. The driver process runs your main() function, sits on a node in the cluster, and is responsible for:
    - maintaining information about the Spark Application
    - responding to a user’s program or input
    - analyzing, distributing, and scheduling work across the executors
2. The executors are responsible for actually carrying out the work:
    - executing code assigned to it by the driver
    - reporting the state of the computation on that executor back to the driver node

The cluster manager controls physical machines and allocates resources to Spark Applications - can be multiple Spark Applications running on a cluster at the same time.
The Spark UI displays information on the state of your Spark jobs, its environment, and cluster state. The Spark UI is available on port 4040 of the driver node.

### Spark’s language APIs

- Scala - Spark is primarily written in [Scala](https://spark.apache.org/docs/latest/api/scala/org/apache/spark/index.html)
- [Java](https://spark.apache.org/docs/latest/api/java/index.html)
- Python as [PySpark](https://spark.apache.org/docs/latest/api/python/index.html)
- [SQL](https://spark.apache.org/docs/latest/api/sql/index.html) - a subset of the ANSI SQL 2003 standard.
- R as a part of Spark core [SparkR](https://spark.apache.org/docs/latest/api/R/index.html)

Python and R code Spark translates into code that it then can run on the executor JVMs.

### Spark Abstractions

Spark has several core abstractions:

1. Structured APIs:
    - Datasets - for writing statically typed code in Java and Scala
    - DataFrames - the easiest and most efficient, available in all languages and can span thousands of computers. DataFrames are simply Datasets of Type Row.
    - SQL Tables
2. Low-level APIs:
    - Resilient Distributed Datasets (RDDs)
    - Distributed Variables

These different abstractions all represent distributed collections of data. Core data structures are immutable.

#### Partitions

A partition is a collection of rows that sit on one physical machine in the cluster. Partitions represent how the data is physically distributed across the cluster of machines during execution:

- 1 partition - parallelism of only one even with multiple executors
- N partitions and 1 executor - parallelism of 1 based on compute
- N partitions and M executors - parallelism of M

#### Transformations

Transformations are operations applied to any core data structure to create a new one. They are of two types:

- Narrow transformations: Each input partition contributes to only one output partition. Examples include filter and map operations. Reading data is a narrow transformation.
- Wide transformations: Input partitions can contribute to multiple output partitions. This often involves shuffling all the data across multiple partitions. Examples include groupBy and reduce operations.

Transformations are lazily evaluated in Spark, meaning they're not executed until an action is called:

- build a plan of transformations
- compile this plan from transformations to a streamlined physical plan that will run as efficiently as possible across the cluster
- execute the graph of computation instructions when action is called

#### Actions

An action instructs Spark to compute a result from a series of transformations. There are three kinds of actions:

- to view data in the console
- to collect data to native objects in the respective language
- to write to output data sources

To obtain the __execution plan__ of operations in Spark, use [EXPLAIN](https://spark.apache.org/docs/latest/sql-ref-syntax-qry-explain.html) statement or [PySpark explain()](https://spark.apache.org/docs/latest/api/python/reference/pyspark.sql/api/pyspark.sql.DataFrame.explain.html) method.

### Structured Spark Types

Spark is effectively a programming language of its own. Internally, Spark uses an engine called
[Catalyst](https://www.databricks.com/glossary/catalyst-optimizer) that maintains its own type information through the planning and processing of work. Spark types map directly to the different language APIs that Spark maintains (there exists a lookup table for each) - the majority of our manipulations will operate strictly on Spark types.

__Core Classes types__:

- [Column](https://spark.apache.org/docs/latest/api/python/reference/pyspark.sql/api/pyspark.sql.Column.html) - simple type like an integer or string, a complex type like an array or map, or a null value
- [Row](https://spark.apache.org/docs/latest/api/python/reference/pyspark.sql/api/pyspark.sql.Row.html) - a record of data

### Strcutured API Execution

![spark-api-execution](images/spark-api-execution.png)

1. User code created and verified by Spark.
2. If the code is valid, Spark converts it into a Logical Plan. This is an abstract representation of the transformations that need to be performed on the data.
3. The Analyzer checks the unresolved logical plan against a catalog that contains information about all tables and other named objects in the system. If the referenced tables and columns exist, the plan becomes resolved.
4. The Catalyst Optimizer applies a series of optimization rules to the resolved logical plan. These rules rearrange and recombine the operations to find a more efficient execution plan.
5. Spark transforms the optimized logical plan into one or more Physical Plans. These plans describe exactly how to execute the operations on the cluster, including details about data partitioning, distribution, and arrangement.
6. Spark compares the different physical plans using a cost model and picks the most efficient one.
7. Spark generates executable code from the optimal physical plan. This code is a series of transformations on RDDs, the lower-level core data structure in Spark.
8. Spark executes the generated code on the cluster. It reads the input data, applies the transformations, and writes the result.
9. The final result of the computation is sent back to the driver program or written out to an external storage system.
