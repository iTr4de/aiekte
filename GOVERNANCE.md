# Governance

- **Contributor:** anyone who opens an issue or pull request.
- **Reviewer:** a contributor with accepted pages in a topic, invited by its maintainer.
- **Maintainer:** merges changes and is accountable for a topic. Currently @iTr4de for all topics:<br>
  Pierre Bruynaud | CTO BrightNTech AI<br>
  by 7Milestone SAS, Paris, France

## Accepting a page

CI passes, and one person with experience in the topic, other than the author, confirms that the sources support the claims. CI checks structure; it cannot check truth. Pages without that review must use `confidence: low`; `lint` enforces this. Reviews are listed in [REVIEWS.md](REVIEWS.md). A review of one section does not raise the confidence of the page.

## Disagreements

Record competing positions with their sources. If reviewers cannot agree, the topic maintainer decides and explains why in the pull request.
