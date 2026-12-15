"use client";

import { useCallback, useEffect, useState } from "react";
import type { ChangeEvent } from "react";

import {
  deleteKnowledgeDocument,
  listKnowledgeDocuments,
  uploadKnowledgeDocument,
} from "../services/chat.service";
import type { KnowledgeDocument } from "../types/chat";
import { ConfirmationDialog } from "@/app/shared/components/modal/Modal";
import styles from "./KnowledgeLibrary.module.scss";

const ACCEPTED_FILES = ".txt,.md,.html,.htm,.csv,.json,.jsonl,.xlsx,.pdf";
const PAGE_SIZE = 20;

export function KnowledgeLibrary() {
  const [documents, setDocuments] = useState<KnowledgeDocument[]>([]);
  const [search, setSearch] = useState("");
  const [page, setPage] = useState(0);
  const [busy, setBusy] = useState(false);
  const [loadingDocuments, setLoadingDocuments] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [documentToDelete, setDocumentToDelete] =
    useState<KnowledgeDocument | null>(null);
  const [deleteError, setDeleteError] = useState<string | null>(null);

  const refreshDocuments = useCallback(async () => {
    setDocuments(await listKnowledgeDocuments());
  }, []);

  useEffect(() => {
    let active = true;
    listKnowledgeDocuments()
      .then((loadedDocuments) => {
        if (active) setDocuments(loadedDocuments);
      })
      .catch((loadError: unknown) => {
        if (active) {
          setError(
            loadError instanceof Error
              ? loadError.message
              : "Could not load company documents.",
          );
        }
      })
      .finally(() => {
        if (active) setLoadingDocuments(false);
      });
    return () => {
      active = false;
    };
  }, []);

  const filteredDocuments = documents.filter((document) =>
    document.filename
      .toLocaleLowerCase()
      .includes(search.trim().toLocaleLowerCase()),
  );
  const pageCount = Math.ceil(filteredDocuments.length / PAGE_SIZE);
  const currentPage = Math.min(page, Math.max(0, pageCount - 1));
  const visibleDocuments = filteredDocuments.slice(
    currentPage * PAGE_SIZE,
    (currentPage + 1) * PAGE_SIZE,
  );

  async function handleUpload(event: ChangeEvent<HTMLInputElement>) {
    const files = Array.from(event.currentTarget.files ?? []);
    event.currentTarget.value = "";
    if (files.length === 0) return;

    setBusy(true);
    setError(null);
    try {
      for (const file of files) {
        await uploadKnowledgeDocument(file);
      }
      await refreshDocuments();
      setPage(0);
    } catch (uploadError) {
      setError(
        uploadError instanceof Error
          ? uploadError.message
          : "Could not upload the selected document.",
      );
      await refreshDocuments();
    } finally {
      setBusy(false);
    }
  }

  function handleDelete(document: KnowledgeDocument) {
    setDeleteError(null);
    setDocumentToDelete(document);
  }

  async function confirmDeleteDocument() {
    if (!documentToDelete) return;

    setBusy(true);
    setDeleteError(null);
    try {
      await deleteKnowledgeDocument(documentToDelete.id);
      await refreshDocuments();
      setPage(0);
      setDocumentToDelete(null);
    } catch (deleteError) {
      setDeleteError(
        deleteError instanceof Error
          ? deleteError.message
          : "Could not remove the document.",
      );
    } finally {
      setBusy(false);
    }
  }

  function cancelDeleteDocument() {
    if (busy) return;
    setDeleteError(null);
    setDocumentToDelete(null);
  }

  return (
    <section
      className={styles.library}
      aria-labelledby="knowledge-library-heading"
    >
      <div className={styles.heading}>
        <div>
          <h2 id="knowledge-library-heading">Documents</h2>
          <p>{documents.length} indexed</p>
        </div>
        <label className={styles.uploadButton}>
          {busy ? "Working..." : "Add files"}
          <input
            type="file"
            accept={ACCEPTED_FILES}
            multiple
            disabled={busy}
            onChange={handleUpload}
            aria-label="Upload company documents"
          />
        </label>
      </div>

      <div className={styles.toolbar}>
        <label className={styles.search}>
          <span>Search documents</span>
          <input
            type="search"
            value={search}
            onChange={(event) => {
              setSearch(event.currentTarget.value);
              setPage(0);
            }}
            placeholder="Search by filename"
          />
        </label>
        <p className={styles.helpText}>
          TXT, Markdown, HTML, CSV, JSON, XLSX, or PDF · 20 MiB max per file
        </p>
      </div>

      {error && (
        <p className={styles.error} role="alert">
          {error}
        </p>
      )}

      {loadingDocuments ? (
        <p className={styles.emptyState}>Loading company documents...</p>
      ) : documents.length === 0 ? (
        <p className={styles.emptyState}>
          No documents yet. Add files to ground answers in company information.
        </p>
      ) : filteredDocuments.length === 0 ? (
        <p className={styles.emptyState}>No documents match that filename.</p>
      ) : (
        <>
          <div className={styles.tableWrapper}>
            <table className={styles.table}>
              <thead>
                <tr>
                  <th scope="col">Document</th>
                  <th scope="col">Passages</th>
                  <th scope="col">Added</th>
                  <th scope="col">
                    <span className={styles.visuallyHidden}>Actions</span>
                  </th>
                </tr>
              </thead>
              <tbody>
                {visibleDocuments.map((document) => (
                  <tr id={`document-${document.id}`} key={document.id}>
                    <td className={styles.filename} title={document.filename}>
                      {document.filename}
                    </td>
                    <td>{document.chunk_count}</td>
                    <td>
                      <time dateTime={document.created_at}>
                        {new Date(document.created_at).toLocaleDateString()}
                      </time>
                    </td>
                    <td className={styles.actions}>
                      <button
                        type="button"
                        disabled={busy}
                        onClick={() => handleDelete(document)}
                        aria-label={`Remove ${document.filename}`}
                      >
                        Remove
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {pageCount > 1 && (
            <nav
              className={styles.pagination}
              aria-label="Document list pagination"
            >
              <span>
                Showing {currentPage * PAGE_SIZE + 1}-
                {Math.min(
                  (currentPage + 1) * PAGE_SIZE,
                  filteredDocuments.length,
                )}{" "}
                of {filteredDocuments.length}
              </span>
              <div>
                <button
                  type="button"
                  disabled={currentPage === 0}
                  onClick={() => setPage(currentPage - 1)}
                >
                  Previous
                </button>
                <button
                  type="button"
                  disabled={currentPage >= pageCount - 1}
                  onClick={() => setPage(currentPage + 1)}
                >
                  Next
                </button>
              </div>
            </nav>
          )}
        </>
      )}

      {documentToDelete && (
        <ConfirmationDialog
          title="Remove document?"
          description={`Remove "${documentToDelete.filename}" from company knowledge? This cannot be undone.`}
          confirmLabel="Remove document"
          cancelLabel="Keep document"
          pendingLabel="Removing..."
          pending={busy}
          error={deleteError}
          onConfirm={() => void confirmDeleteDocument()}
          onCancel={cancelDeleteDocument}
        />
      )}
    </section>
  );
}
