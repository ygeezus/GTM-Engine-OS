# Your first batch

Goal: ten accounts, a reason for every decision, and one message a person approves. Use known accounts first, so you can tell when the system is wrong.

## See it work
```bash
make first-batch
```
Ten fictional accounts go in. Two come out ready for approval. The report says why each other account stopped.

## Do it with your own
1. Copy the files in `company/` and fill them in, or make a client folder.
2. Choose ten accounts: four you won, three you lost, three you are unsure about.
3. Run `/company-icp-classifier`. If it disagrees with your deal history, fix the ICP first.
4. Add dated signals, then run `/buying-window`.
5. Find one contact for each of the top three. Verify the email and the employer.
6. Write one message with `/cold-email-sequence`, and check it with `/spam-guard`.
7. A person approves the exact copy, list and sender.
8. Set one test with `/experiment-design` before you send.
9. Record what happened with `/add-learning`.

Scale only when the ten make sense.
