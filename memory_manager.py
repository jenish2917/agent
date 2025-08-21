"""
Memory Management System for CodePilot Agent
Based on Memory Prompt.txt and Memory Rating Prompt.txt configurations
"""

import json
import os
import logging
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime, timedelta
from dataclasses import dataclass, asdict
from enum import Enum
import hashlib
import re

# LangChain memory components
from langchain.memory import ConversationBufferMemory, ConversationSummaryMemory
from langchain.schema import BaseMessage, HumanMessage, AIMessage


class MemoryType(Enum):
    """Types of memories that can be stored"""
    USER_PREFERENCE = "user_preference"
    WORKFLOW_PATTERN = "workflow_pattern"
    TECHNICAL_PREFERENCE = "technical_preference"
    PAIN_POINT = "pain_point"
    EXPLICIT_REQUEST = "explicit_request"
    RECURRING_THEME = "recurring_theme"


@dataclass
class Memory:
    """Represents a single memory item"""
    id: str
    content: str
    memory_type: MemoryType
    importance_score: int  # 1-5 scale
    confidence: float  # 0.0-1.0 scale
    created_at: datetime
    last_accessed: datetime
    access_count: int
    tags: List[str]
    context: Optional[str] = None
    source_conversation: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert memory to dictionary for serialization"""
        data = asdict(self)
        data['memory_type'] = self.memory_type.value
        data['created_at'] = self.created_at.isoformat()
        data['last_accessed'] = self.last_accessed.isoformat()
        return data
        
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Memory':
        """Create memory from dictionary"""
        data['memory_type'] = MemoryType(data['memory_type'])
        data['created_at'] = datetime.fromisoformat(data['created_at'])
        data['last_accessed'] = datetime.fromisoformat(data['last_accessed'])
        return cls(**data)


class MemoryRater:
    """
    Rates memories based on the criteria from Memory Prompt.txt
    Implements the scoring system (1-5) for memory worthiness
    """
    
    def __init__(self):
        self.logger = logging.getLogger("memory_rater")
        
    def rate_memory(self, memory_content: str, conversation_context: str = "") -> Tuple[int, str]:
        """
        Rate a memory's worthiness on a 1-5 scale
        
        Args:
            memory_content: The memory content to rate
            conversation_context: Context from the conversation
            
        Returns:
            Tuple of (score, justification)
        """
        score = 1
        justification = "Default low score"
        
        # Check for explicit requests to remember
        if self._is_explicit_request(memory_content, conversation_context):
            return 5, "User explicitly asked to remember this"
            
        # Check for negative indicators (score 1-2)
        if self._is_task_specific(memory_content):
            return 1, "Memory is specific to current task/files and not broadly applicable"
            
        if self._is_too_vague(memory_content):
            return 1, "Memory is too vague or obvious to be actionable"
            
        if self._is_obvious_principle(memory_content):
            return 2, "Memory describes common/obvious software engineering principles"
            
        # Check for positive indicators (score 4-5)
        if self._is_specific_actionable_preference(memory_content):
            score = 4
            justification = "Specific and actionable preference that affects code"
            
        if self._is_clear_technology_choice(memory_content):
            score = 5
            justification = "Clear technology or workflow preference"
            
        if self._is_workflow_preference(memory_content):
            score = 5
            justification = "Clear workflow preference with concrete steps"
            
        # Default to middle range if uncertain
        if score == 1 and not self._has_clear_negative_indicators(memory_content):
            score = 3
            justification = "Uncertain - assigning middle score"
            
        return score, justification
        
    def _is_explicit_request(self, content: str, context: str) -> bool:
        """Check if user explicitly asked to remember something"""
        explicit_phrases = [
            "remember this", "please remember", "keep in mind", 
            "don't forget", "make note", "save this preference"
        ]
        combined_text = (content + " " + context).lower()
        return any(phrase in combined_text for phrase in explicit_phrases)
        
    def _is_task_specific(self, content: str) -> bool:
        """Check if memory is tied to specific current task/files"""
        task_indicators = [
            "this function", "this file", "this component", "this class",
            "the current", "in this project", "for this task",
            "utils.ts", "calculateTotal", "specific endpoint",
            "this view", "this element"
        ]
        content_lower = content.lower()
        return any(indicator in content_lower for indicator in task_indicators)
        
    def _is_too_vague(self, content: str) -> bool:
        """Check if memory is too vague to be actionable"""
        vague_patterns = [
            r"user (likes|wants|prefers) .* code",
            r"testing is important",
            r"error handling",
            r"code organization",
            r"well.organized",
            r"good (programming|engineering)",
            r"user often needs"
        ]
        content_lower = content.lower()
        return any(re.search(pattern, content_lower) for pattern in vague_patterns)
        
    def _is_obvious_principle(self, content: str) -> bool:
        """Check if memory describes obvious software engineering principles"""
        obvious_principles = [
            "separation of concerns", "dry principle", "solid principles",
            "kiss principle", "yagni", "single responsibility",
            "break down complex issues", "identify problematic changes",
            "modular design", "clean code"
        ]
        content_lower = content.lower()
        return any(principle in content_lower for principle in obvious_principles)
        
    def _is_specific_actionable_preference(self, content: str) -> bool:
        """Check if memory contains specific, actionable preferences"""
        specific_patterns = [
            r"functions under \d+ lines",
            r"use async/await",
            r"enable \w+Checks",
            r"always use \w+",
            r"prefer \w+ over \w+",
            r"run ['\"].*['\"] (before|after)",
            r"keep \w+ under \d+"
        ]
        content_lower = content.lower()
        return any(re.search(pattern, content_lower) for pattern in specific_patterns)
        
    def _is_clear_technology_choice(self, content: str) -> bool:
        """Check if memory represents clear technology choices"""
        tech_patterns = [
            r"prefer \w+ for \w+",
            r"use \w+ instead of \w+",
            r"frontend.*uses \w+",
            r"backend.*uses \w+",
            r"always use \w+ for"
        ]
        content_lower = content.lower()
        return any(re.search(pattern, content_lower) for pattern in tech_patterns)
        
    def _is_workflow_preference(self, content: str) -> bool:
        """Check if memory represents workflow preferences"""
        workflow_indicators = [
            "write tests before", "run npm install before",
            "always check", "first do", "before implementing",
            "workflow:", "process:", "steps:"
        ]
        content_lower = content.lower()
        return any(indicator in content_lower for indicator in workflow_indicators)
        
    def _has_clear_negative_indicators(self, content: str) -> bool:
        """Check if memory has clear negative indicators"""
        return (self._is_task_specific(content) or 
                self._is_too_vague(content) or 
                self._is_obvious_principle(content))


class ConversationAnalyzer:
    """
    Analyzes conversations to extract potential memories
    Based on Memory Rating Prompt.txt criteria
    """
    
    def __init__(self, rater: MemoryRater):
        self.rater = rater
        self.logger = logging.getLogger("conversation_analyzer")
        
    def analyze_conversation(self, messages: List[BaseMessage]) -> List[Memory]:
        """
        Analyze a conversation and extract potential memories
        
        Args:
            messages: List of conversation messages
            
        Returns:
            List of extracted memories
        """
        memories = []
        conversation_text = self._messages_to_text(messages)
        
        # Extract potential memories from user messages
        user_messages = [msg for msg in messages if isinstance(msg, HumanMessage)]
        
        for msg in user_messages:
            potential_memories = self._extract_from_message(msg.content, conversation_text)
            memories.extend(potential_memories)
            
        # Look for patterns across the conversation
        pattern_memories = self._extract_patterns(conversation_text)
        memories.extend(pattern_memories)
        
        # Filter out low-quality memories
        filtered_memories = [m for m in memories if m.importance_score >= 3]
        
        return filtered_memories
        
    def _messages_to_text(self, messages: List[BaseMessage]) -> str:
        """Convert messages to text for analysis"""
        text_parts = []
        for msg in messages:
            role = "User" if isinstance(msg, HumanMessage) else "Assistant"
            text_parts.append(f"{role}: {msg.content}")
        return "\n".join(text_parts)
        
    def _extract_from_message(self, message: str, context: str) -> List[Memory]:
        """Extract potential memories from a single message"""
        memories = []
        
        # Look for preference statements
        preference_patterns = [
            r"I (prefer|like|want|need) (.*)",
            r"(Always|Never) (.*)",
            r"Use (.*) instead of (.*)",
            r"Make sure to (.*)",
            r"Remember to (.*)"
        ]
        
        for pattern in preference_patterns:
            matches = re.finditer(pattern, message, re.IGNORECASE)
            for match in matches:
                memory_content = match.group(0)
                score, justification = self.rater.rate_memory(memory_content, context)
                
                if score >= 3:  # Only include worthwhile memories
                    memory = Memory(
                        id=self._generate_memory_id(memory_content),
                        content=memory_content,
                        memory_type=self._classify_memory(memory_content),
                        importance_score=score,
                        confidence=0.8,
                        created_at=datetime.now(),
                        last_accessed=datetime.now(),
                        access_count=0,
                        tags=self._extract_tags(memory_content),
                        context=justification,
                        source_conversation=context[:200] + "..."
                    )
                    memories.append(memory)
                    
        return memories
        
    def _extract_patterns(self, conversation: str) -> List[Memory]:
        """Extract recurring patterns from conversation"""
        memories = []
        
        # Look for repeated themes
        repeated_topics = self._find_repeated_topics(conversation)
        for topic, count in repeated_topics.items():
            if count >= 2:  # Mentioned multiple times
                memory_content = f"User frequently asks about {topic}"
                score, justification = self.rater.rate_memory(memory_content, conversation)
                
                if score >= 3:
                    memory = Memory(
                        id=self._generate_memory_id(memory_content),
                        content=memory_content,
                        memory_type=MemoryType.RECURRING_THEME,
                        importance_score=score,
                        confidence=0.7,
                        created_at=datetime.now(),
                        last_accessed=datetime.now(),
                        access_count=0,
                        tags=[topic],
                        context=justification
                    )
                    memories.append(memory)
                    
        return memories
        
    def _classify_memory(self, content: str) -> MemoryType:
        """Classify the type of memory"""
        content_lower = content.lower()
        
        if any(word in content_lower for word in ["prefer", "like", "want"]):
            return MemoryType.USER_PREFERENCE
        elif any(word in content_lower for word in ["always", "never", "workflow"]):
            return MemoryType.WORKFLOW_PATTERN
        elif any(word in content_lower for word in ["use", "framework", "library"]):
            return MemoryType.TECHNICAL_PREFERENCE
        elif any(word in content_lower for word in ["avoid", "problem", "issue"]):
            return MemoryType.PAIN_POINT
        elif any(word in content_lower for word in ["remember", "note", "keep"]):
            return MemoryType.EXPLICIT_REQUEST
        else:
            return MemoryType.USER_PREFERENCE
            
    def _extract_tags(self, content: str) -> List[str]:
        """Extract relevant tags from memory content"""
        tags = []
        
        # Technical terms
        tech_terms = [
            "python", "javascript", "react", "vue", "angular", "nodejs",
            "async", "await", "promise", "typescript", "testing", "git"
        ]
        
        content_lower = content.lower()
        for term in tech_terms:
            if term in content_lower:
                tags.append(term)
                
        return tags
        
    def _find_repeated_topics(self, conversation: str) -> Dict[str, int]:
        """Find topics that are mentioned multiple times"""
        # Simple implementation - count common programming terms
        topics = {}
        programming_terms = [
            "function", "class", "method", "variable", "array", "object",
            "database", "api", "server", "client", "frontend", "backend",
            "bug", "error", "exception", "test", "debug", "deploy"
        ]
        1
        conversation_lower = conversation.lower()
        for term in programming_terms:
            count = conversation_lower.count(term)
            if count > 0:
                topics[term] = count
                
        return topics
        
    def _generate_memory_id(self, content: str) -> str:
        """Generate unique ID for memory"""
        return hashlib.md5(content.encode()).hexdigest()[:12]


class MemoryManager:
    """
    Main memory management system for CodePilot agent
    Integrates with LangChain memory and provides long-term storage
    """
    
    def __init__(self, storage_path: str = "./memories"):
        self.storage_path = storage_path
        self.logger = logging.getLogger("memory_manager")
        
        # Ensure storage directory exists
        os.makedirs(storage_path, exist_ok=True)
        
        # Initialize components
        self.rater = MemoryRater()
        self.analyzer = ConversationAnalyzer(self.rater)
        
        # In-memory storage
        self.memories: Dict[str, Memory] = {}
        self.memory_index: Dict[str, List[str]] = {}  # tag -> memory_ids
        
        # LangChain memory integration
        self.conversation_memory = ConversationBufferMemory(return_messages=True)
        
        # Load existing memories
        self._load_memories()
        
    def add_memory(self, content: str, memory_type: MemoryType = MemoryType.USER_PREFERENCE,
                   context: str = "", explicit: bool = False) -> Optional[Memory]:
        """
        Add a new memory
        
        Args:
            content: Memory content
            memory_type: Type of memory
            context: Additional context
            explicit: Whether this was explicitly requested by user
            
        Returns:
            Created memory or None if not worthy
        """
        # Rate the memory
        if explicit:
            score = 5
            justification = "Explicitly requested by user"
        else:
            score, justification = self.rater.rate_memory(content, context)
            
        # Only store memories with score >= 3
        if score < 3:
            self.logger.debug(f"Memory rejected (score {score}): {content}")
            return None
            
        memory = Memory(
            id=self._generate_memory_id(content),
            content=content,
            memory_type=memory_type,
            importance_score=score,
            confidence=0.9 if explicit else 0.7,
            created_at=datetime.now(),
            last_accessed=datetime.now(),
            access_count=0,
            tags=self._extract_tags(content),
            context=justification,
            source_conversation=context[:200] + "..." if context else None
        )
        
        # Store memory
        self.memories[memory.id] = memory
        self._index_memory(memory)
        self._save_memory(memory)
        
        self.logger.info(f"Added memory (score {score}): {content[:50]}...")
        return memory
        
    def retrieve_memories(self, query: str = "", tags: List[str] = None,
                         memory_type: MemoryType = None, limit: int = 10) -> List[Memory]:
        """
        Retrieve relevant memories
        
        Args:
            query: Search query
            tags: Filter by tags
            memory_type: Filter by memory type
            limit: Maximum number of memories to return
            
        Returns:
            List of relevant memories
        """
        candidates = list(self.memories.values())
        
        # Filter by memory type
        if memory_type:
            candidates = [m for m in candidates if m.memory_type == memory_type]
            
        # Filter by tags
        if tags:
            candidates = [m for m in candidates if any(tag in m.tags for tag in tags)]
            
        # Search by content if query provided
        if query:
            query_lower = query.lower()
            scored_candidates = []
            for memory in candidates:
                relevance_score = self._calculate_relevance(memory, query_lower)
                if relevance_score > 0:
                    scored_candidates.append((memory, relevance_score))
                    
            # Sort by relevance and importance
            scored_candidates.sort(key=lambda x: (x[1], x[0].importance_score), reverse=True)
            candidates = [m for m, _ in scored_candidates]
            
        else:
            # Sort by importance and recency
            candidates.sort(key=lambda m: (m.importance_score, m.last_accessed), reverse=True)
            
        # Update access count and time
        results = candidates[:limit]
        for memory in results:
            memory.access_count += 1
            memory.last_accessed = datetime.now()
            self._save_memory(memory)
            
        return results
        
    def process_conversation(self, messages: List[BaseMessage]) -> List[Memory]:
        """
        Process conversation messages to extract and store memories
        
        Args:
            messages: Conversation messages
            
        Returns:
            List of newly created memories
        """
        new_memories = self.analyzer.analyze_conversation(messages)
        
        stored_memories = []
        for memory in new_memories:
            # Check for duplicates
            if not self._is_duplicate(memory):
                self.memories[memory.id] = memory
                self._index_memory(memory)
                self._save_memory(memory)
                stored_memories.append(memory)
                self.logger.info(f"Stored conversation memory: {memory.content[:50]}...")
                
        return stored_memories
        
    def get_memory_summary(self) -> Dict[str, Any]:
        """Get summary of stored memories"""
        type_counts = {}
        for memory in self.memories.values():
            type_name = memory.memory_type.value
            type_counts[type_name] = type_counts.get(type_name, 0) + 1
            
        return {
            "total_memories": len(self.memories),
            "by_type": type_counts,
            "high_importance": len([m for m in self.memories.values() if m.importance_score >= 4]),
            "recent_memories": len([m for m in self.memories.values() 
                                  if m.created_at > datetime.now() - timedelta(days=7)])
        }
        
    def cleanup_memories(self, max_age_days: int = 30, min_importance: int = 3):
        """Clean up old, low-importance memories"""
        cutoff_date = datetime.now() - timedelta(days=max_age_days)
        
        to_remove = []
        for memory_id, memory in self.memories.items():
            if (memory.created_at < cutoff_date and 
                memory.importance_score < min_importance and 
                memory.access_count < 2):
                to_remove.append(memory_id)
                
        for memory_id in to_remove:
            self._remove_memory(memory_id)
            
        self.logger.info(f"Cleaned up {len(to_remove)} old memories")
        
    def _calculate_relevance(self, memory: Memory, query: str) -> float:
        """Calculate relevance score between memory and query"""
        content_lower = memory.content.lower()
        query_words = query.split()
        
        score = 0.0
        for word in query_words:
            if word in content_lower:
                score += 1.0
            elif any(word in tag for tag in memory.tags):
                score += 0.5
                
        return score / len(query_words) if query_words else 0.0
        
    def _is_duplicate(self, new_memory: Memory) -> bool:
        """Check if memory is duplicate of existing one"""
        for existing in self.memories.values():
            if self._memory_similarity(new_memory, existing) > 0.8:
                return True
        return False
        
    def _memory_similarity(self, mem1: Memory, mem2: Memory) -> float:
        """Calculate similarity between two memories"""
        # Simple word overlap similarity
        words1 = set(mem1.content.lower().split())
        words2 = set(mem2.content.lower().split())
        
        if not words1 and not words2:
            return 0.0
            
        intersection = len(words1.intersection(words2))
        union = len(words1.union(words2))
        
        return intersection / union if union > 0 else 0.0
        
    def _index_memory(self, memory: Memory):
        """Add memory to search index"""
        for tag in memory.tags:
            if tag not in self.memory_index:
                self.memory_index[tag] = []
            self.memory_index[tag].append(memory.id)
            
    def _extract_tags(self, content: str) -> List[str]:
        """Extract tags from memory content"""
        # Use the analyzer's tag extraction
        return self.analyzer._extract_tags(content)
        
    def _generate_memory_id(self, content: str) -> str:
        """Generate unique ID for memory"""
        return hashlib.md5(content.encode()).hexdigest()[:12]
        
    def _save_memory(self, memory: Memory):
        """Save memory to disk"""
        filename = os.path.join(self.storage_path, f"{memory.id}.json")
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(memory.to_dict(), f, indent=2, default=str)
            
    def _load_memories(self):
        """Load memories from disk"""
        if not os.path.exists(self.storage_path):
            return
            
        for filename in os.listdir(self.storage_path):
            if filename.endswith('.json'):
                filepath = os.path.join(self.storage_path, filename)
                try:
                    with open(filepath, 'r', encoding='utf-8') as f:
                        data = json.load(f)
                        memory = Memory.from_dict(data)
                        self.memories[memory.id] = memory
                        self._index_memory(memory)
                except Exception as e:
                    self.logger.error(f"Error loading memory {filename}: {e}")
                    
        self.logger.info(f"Loaded {len(self.memories)} memories from disk")
        
    def _remove_memory(self, memory_id: str):
        """Remove memory from storage and index"""
        if memory_id in self.memories:
            memory = self.memories[memory_id]
            
            # Remove from index
            for tag in memory.tags:
                if tag in self.memory_index:
                    self.memory_index[tag] = [mid for mid in self.memory_index[tag] if mid != memory_id]
                    
            # Remove from memory
            del self.memories[memory_id]
            
            # Remove file
            filename = os.path.join(self.storage_path, f"{memory_id}.json")
            if os.path.exists(filename):
                os.remove(filename)


# Example usage and testing
if __name__ == "__main__":
    # Test the memory system
    memory_manager = MemoryManager()
    
    # Test adding memories
    test_memories = [
        "Keep functions under 50 lines to maintain readability",
        "Use async/await style rather than promise chaining", 
        "The calculateTotal function in utils.ts needs refactoring",  # Should be rejected
        "User likes well-organized code",  # Should be rejected as too vague
        "Prefer React for new UI work over Vue"
    ]
    
    for content in test_memories:
        memory = memory_manager.add_memory(content)
        if memory:
            print(f"✓ Added: {content} (score: {memory.importance_score})")
        else:
            print(f"✗ Rejected: {content}")
            
    # Test retrieval
    print(f"\nStored {len(memory_manager.memories)} memories")
    
    # Get summary
    summary = memory_manager.get_memory_summary()
    print(f"Memory summary: {summary}")
    
    # Test search
    results = memory_manager.retrieve_memories("function", limit=3)
    print(f"\nSearch results for 'function': {len(results)} found")
    for result in results:
        print(f"  - {result.content}")
