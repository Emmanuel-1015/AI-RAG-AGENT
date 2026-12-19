# Research Desk

A local assistant for research papers. You upload PDFs, then ask questions, request a summary, or generate flashcards, a quiz, and a contradiction check. Answers cite the file name, page, and the passage that was retrieved.

The interface uses the maroon `#84033A` and blue `#005BA5` from [qnb.com](https://www.qnb.com). Everything runs on this computer through [Ollama](https://ollama.com). No paper text is sent to a cloud model.

Text-based PDFs only. A scanned page has no text layer, so it cannot be indexed.

## Setup

Use Python 3.14. From the project folder:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
copy .env.example .env
```

Install Ollama, then pull the chat model and the embedding model:

```powershell
ollama pull qwen2.5:7b
ollama pull nomic-embed-text
```

`qwen2.5:7b` is a mid-size model for a machine with 16 GB of RAM or more. To use a different installed model, change `OLLAMA_MODEL` in `.env`.

## Run

Open two terminals in the project folder.

```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --port 8000
```

```powershell
.\.venv\Scripts\python.exe -m streamlit run streamlit_app/app.py
```

Open the Streamlit address it prints, usually http://localhost:8501.

1. In **Library**, add one or more PDFs.
2. In the sidebar, leave checked the documents a question may use.
3. Use **Chat**, **Summary**, **Flashcards**, **Quiz**, or **Contradictions**.

A reply can take a minute or two while the 7B model runs.

## How citations work

Each PDF is read page by page. Pages are split into overlapping passages and embedded into a local LlamaIndex file store in `data/index`. A question retrieves the nearest passages from the documents in scope. The model may only use those passages and must refer to their ids. The app maps each id back to the file name, page number, and passage text. Passages the model cites are marked **Cited**. The other retrieved passages stay visible as **Retrieved**.

ChromaDB was the first choice of vector database. On this PC, Windows application control blocks the gRPC library Chroma needs to start, so the index uses LlamaIndex's built-in file store instead. Document filters and page numbers work the same way.

## If OneDrive locks the index

The `data` folder holds the PDFs and the search index. If OneDrive locks those files, set `DATA_DIR` in `.env` to a folder outside OneDrive, for example `C:\Users\emman\AppData\Local\research-desk`.

## Tests

```powershell
.\.venv\Scripts\python.exe -m pytest
```

The tests check chunking, citation parsing, and indexing with stand-in embeddings. They do not call Ollama.
