import os
from langchain_community.document_loaders import TextLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_openai import OpenAIEmbeddings, ChatOpenAI
from langchain_community.vectorstores import Chroma
from langchain_community.retrievers import BM25Retriever
from langchain.retrievers import EnsembleRetriever
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import RunnablePassthrough
from langchain_core.output_parsers import StrOutputParser

# 1. Setup API Keys (Replace with your actual key or set it in your environment)
os.environ["OPENAI_API_KEY"] = "your-openai-api-key"

# 2. Define Sample Documents
# Note how some facts rely on exact IDs/numbers, which classic Vector RAG often misses.
documents = [
    "Project Orion (ID: PRJ-99) focuses on deep-space communications using specialized laser arrays.",
    "Project Artemis (ID: PRJ-102) is centered on lunar base life-support optimization systems.",
    "The budget allocated for the Q3 deep-space expansion initative is $4.5 million dollars.",
    "Employee benefits include comprehensive dental, vision, and mental health coverage up to $5000."
]

# 3. Text Chunking
# Advanced RAG uses thoughtful chunk sizes and overlaps to preserve sentence boundaries.
text_splitter = RecursiveCharacterTextSplitter(chunk_size=200, chunk_overlap=20)
chunks = text_splitter.create_documents(documents)

# 4. Create Retriever 1: Dense Semantic Vector Search (Chroma)
# Finds conceptual matches based on meaning, even if exact words don't match.
embeddings = OpenAIEmbeddings(model="text-embedding-3-small")
vectorstore = Chroma.from_documents(chunks, embeddings)
vector_retriever = vectorstore.as_retriever(search_kwargs={"k": 2})

# 5. Create Retriever 2: Sparse Keyword Search (BM25)
# Finds exact string lookups (great for product IDs, names, or serial numbers).
bm25_retriever = BM25Retriever.from_documents(chunks)
bm25_retriever.k = 2

# 6. Establish the Advanced Feature: Ensemble Retriever (Hybrid Search)
# Merges results from both retrievers using Reciprocal Rank Fusion (RRF).
# Setting weights to 0.5 balances semantic understanding with absolute keyword accuracy.
hybrid_retriever = EnsembleRetriever(
    retrievers=[vector_retriever, bm25_retriever], 
    weights=[0.5, 0.5]
)

# 7. Construct Prompt and Generation Chain
prompt_template = """You are an assistant answering questions strictly based on the provided context.
If you do not know the answer based on the context, say that you don't know.

Context:
{context}

Question: {question}
Answer:"""

prompt = ChatPromptTemplate.from_template(prompt_template)
llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)

# Build the LCEL (LangChain Expression Language) pipeline
rag_chain = (
    {"context": hybrid_retriever, "question": RunnablePassthrough()}
    | prompt
    | llm
    | StrOutputParser()
)

# 8. Run a Query
# A query searching for an exact ID string leverages the BM25 component cleanly.
query = "What is the focus of PRJ-99?"
response = rag_chain.invoke(query)

print(f"Query: {query}")
print(f"Response: {response}")
