# AI Reader — Intelligent Book Summaries

## Skill Description

Distills an entire book into structured, essential content. Decides what to keep based on your reading purpose, extracts key knowledge points chapter by chapter, builds a cross-chapter knowledge graph that links concepts, and validates the summary through a multi-role, defense-style review. Supports EPUB/MD/TXT/PDF formats.

## Use Cases

- No time to finish a book but want a distilled summary
- Reading a technical/reference book and need structured notes
- Want to understand how the book's concepts relate to each other
- Preparing a book-sharing session or a book review
- Re-reading a book and quickly revisiting the key points

## Execution Flow

### Phase 1: Text Extraction

```bash
python3 modules/extract_book.py 图书.pdf --pretty
```

Parses the book into chapter-level JSON, split by chapter. Supported formats:

| Format | Dependency |
|------|------|
| EPUB | Built-in support |
| Markdown | Built-in support |
| TXT | Built-in support |
| PDF | `pdftotext` (poppler-utils) |

### Phase 2: Close Reading, Chapter by Chapter

Extract 4-6 key knowledge units (chunks) from each chapter, covering:
- Core concepts and definitions
- Key arguments and evidence
- Counterintuitive or controversial views
- Transferable practical methods

**Iron rule**: extract immediately after finishing each chapter; do not skip chapters, and do not read everything first and extract afterward.

### Phase 3: Concept Linking

Mine cross-chapter concept relationships and build a knowledge graph:

| Relation | Example |
|------|------|
| A → B | A causes/influences B |
| A ← B | A is a sub-concept of B |
| A ↔ B | A and B are interrelated |

Include at least 3 cross-chapter links, and find the "snake" that runs through the whole book.

### Phase 4: Multi-Role Review

Defense-style review from multiple roles:
1. The AI writes the summary draft
2. The user questions and challenges it
3. The AI defends and fills in the gaps
4. Check whether the summary covers the user's reading purpose

### Phase 5: Deliverables

Output structured reading notes, including:
- Whole-book overview (one-sentence summary)
- Chapter summaries (3-5 points per chapter)
- Knowledge graph (concept-relationship map)
- Notable quotes
- Personal reflections and an action list

## Dependent Skills

- A `python3` environment
- PDF parsing requires `poppler-utils` (`sudo apt install poppler-utils`)

## Outputs

1. **Structured reading notes**: Markdown format
2. **Knowledge graph**: concept-relation table
3. **Chapter summary collection**: 3-5 key points per chapter

## Notes

1. Pause after each phase, ask the user whether it is satisfactory, and proceed to the next phase only after confirmation
2. The knowledge graph must include at least 3 cross-chapter links; avoid being too sparse
3. Do not write the summary as dry officialese like "This book introduces..."
4. Counterintuitive or controversial views must not be omitted
5. Never skip user confirmation and deliver results directly
