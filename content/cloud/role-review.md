---
title: "Cloud security"
description: "Distinguish who may assume an IAM role from what the resulting session may do."
class: defensive
type: overview
status: "unverified"
platform:
  - "AWS"
domain: "cloud"
difficulty: "foundational"
certifications:
  - "Security+"
  - "CRTE"
references:
  - aws-iam-roles
tools:
  - AWS IAM console
---

## Review

For an AWS role, record the trusted principal and conditions in its trust policy. Then inspect its attached permissions, applicable boundaries and organization policies. A policy attached to the role answers only part of the access question.

## Evidence to collect

Review a sanitized role export. Name one workload that needs the role, one action it needs, and the resource it should reach. Ask the workload owner to validate that combination before retiring a broader grant.
