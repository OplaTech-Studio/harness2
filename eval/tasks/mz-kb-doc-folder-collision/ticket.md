# Uploading same-named documents from different folders collides

Uploading a folder of knowledge-base documents fails when two documents in different folders share a file name (for example api/README.md and db/README.md): the second upload is refused as colliding with the first, even though they are different documents, so a folder upload cannot store both. Documents from different folders must stay distinct and both be stored, while re-uploading the same document must still replace its previous version.

Fix the bug in this repository. Run the relevant tests to check your work.
