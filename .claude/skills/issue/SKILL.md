---
name: issue
description: Work one GitHub issue through the test writer, coder and reviewer
disable-model-invocation: true
---

Work on GitHub issue $ARGUMENTS. You are the coder.

1. Read it with `gh issue view $ARGUMENTS`. If it has no "done when" lines, stop and ask for them.
2. Create a branch from an up-to-date main.
3. Call the test-writer subagent. Give it the issue number and text only, not your ideas about the code.
4. Show Abh the list of tests, one plain sentence each, and the failing run. STOP and wait for approval.
5. Commit the approved tests on their own, with a message that starts with "test:".
6. Write the smallest code that makes them pass. Run ./check.sh after each change. After three failed attempts at the same problem, stop and explain.
7. Run `git diff <the test commit> -- src/python/tests 'src/js/**/*.test.js'`. It must print nothing. If it doesn't, stop and say so.
8. Push and open a pull request with `gh pr create`. The description has "Closes #$ARGUMENTS", what changed in plain words, and the ./check.sh output. STOP. Never merge.

When Abh asks you to handle the review: explain each comment in one sentence and say whether you agree. Fix only the ones Abh picks.
