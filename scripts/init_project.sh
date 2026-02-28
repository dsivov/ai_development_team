#!/bin/bash
# Initialize a new project from the template
# Usage: ./scripts/init_project.sh <project_name>

set -e

PROJECT_NAME=$1
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(dirname "$SCRIPT_DIR")"
TEMPLATE_DIR="$REPO_ROOT/projects/_template"
PROJECT_DIR="$REPO_ROOT/projects/$PROJECT_NAME"

if [ -z "$PROJECT_NAME" ]; then
    echo "Usage: ./scripts/init_project.sh <project_name>"
    echo ""
    echo "Creates a new project directory from the template."
    exit 1
fi

if [ "$PROJECT_NAME" = "_template" ]; then
    echo "Error: Cannot use '_template' as a project name."
    exit 1
fi

if [ -d "$PROJECT_DIR" ]; then
    echo "Error: Project '$PROJECT_NAME' already exists at $PROJECT_DIR"
    exit 1
fi

if [ ! -d "$TEMPLATE_DIR" ]; then
    echo "Error: Template directory not found at $TEMPLATE_DIR"
    exit 1
fi

echo "Creating project '$PROJECT_NAME'..."

# Copy template
cp -r "$TEMPLATE_DIR" "$PROJECT_DIR"

# Replace placeholders in all markdown files
find "$PROJECT_DIR" -name "*.md" -exec sed -i "s/<project_name>/$PROJECT_NAME/g" {} +
find "$PROJECT_DIR" -name "*.md" -exec sed -i "s/<date>/$(date -u +%Y-%m-%dT%H:%M:%SZ)/g" {} +

# Ensure directories exist
mkdir -p "$PROJECT_DIR/src"
mkdir -p "$PROJECT_DIR/tests/unit"
mkdir -p "$PROJECT_DIR/tests/e2e"
mkdir -p "$PROJECT_DIR/docs"

# Add .gitkeep files to empty directories
touch "$PROJECT_DIR/src/.gitkeep"
touch "$PROJECT_DIR/tests/unit/.gitkeep"
touch "$PROJECT_DIR/tests/e2e/.gitkeep"
touch "$PROJECT_DIR/docs/.gitkeep"

echo ""
echo "Project '$PROJECT_NAME' created at: $PROJECT_DIR"
echo ""
echo "Directory structure:"
find "$PROJECT_DIR" -not -path '*/\.*' | sed "s|$REPO_ROOT/||" | sort
echo ""
echo "Next steps:"
echo "  1. Edit projects/$PROJECT_NAME/PROJECT.md with project details"
echo "  2. Run /init-session <role> $PROJECT_NAME to start working"
