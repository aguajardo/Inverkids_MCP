# Endpoint Constants
BASE = "/api"

# Modules
MCP_MODULES = f"{BASE}/mcp/get_modules"
MCP_MODULES_BY_WHITE_LABEL = f"{BASE}/mcp/get_modules_by_white_label"
MCP_MODULES_BY_LEVEL_AND_WHITE_LABEL = f"{BASE}/mcp/get_modules_by_level_and_white_label"
MCP_MODULES_BY_NUMBER = f"{BASE}/mcp/get_modules_by_number"

# Modules – search & detail
MCP_MODULE_DETAIL = f"{BASE}/mcp/get_module_detail"


# Topics
MCP_TOPICS = f"{BASE}/mcp/get_topics"
MCP_TOPICS_BY_LEVEL = f"{BASE}/mcp/get_topics_by_level"
MCP_TOPICS_BY_TAGS = f"{BASE}/mcp/get_topics_by_tags"

# Topics – search & detail
MCP_TOPIC_DETAIL = f"{BASE}/mcp/get_topic_detail"


# Activities
MCP_ACTIVITIES_BY_MODULE = f"{BASE}/mcp/get_activities_by_module"
MCP_ACTIVITIES_BY_LEVEL = f"{BASE}/mcp/get_activities_by_level"

# Activities – relations & search
MCP_ACTIVITIES_BY_SKILL = f"{BASE}/mcp/get_activities_by_skill"

# Activity detail
MCP_ACTIVITY_DETAIL = f"{BASE}/mcp/get_activity_detail"

# Activity PDF generation
MCP_GENERATE_ACTIVITY = f"{BASE}/mcp/generate_activity"

# Component alternatives
MCP_COMPONENT_ALTERNATIVES_ENSURE_INVENTORY = f"{BASE}/component_alternatives/ensure_inventory"


# Texts
MCP_TEXTS = f"{BASE}/mcp/get_texts"
MCP_TEXTS_BY_MODULE = f"{BASE}/mcp/get_texts_by_module"
MCP_TEXTS_BY_TOPIC = f"{BASE}/mcp/get_texts_by_topic"
MCP_TEXTS_BY_LEVEL = f"{BASE}/mcp/get_texts_by_level"

# Texts – classification & search
MCP_TEXTS_BY_TYPE = f"{BASE}/mcp/get_texts_by_type"
MCP_TEXTS_BY_SKILL = f"{BASE}/mcp/get_texts_by_skill"

# Text detail
MCP_TEXT_DETAIL = f"{BASE}/mcp/get_text_detail"


# Skills
MCP_SKILLS = f"{BASE}/mcp/get_skills"
MCP_SEARCH_SKILLS_BY_KEYWORDS = f"{BASE}/mcp/search_skills_by_keywords"
MCP_SKILL_DETAIL = f"{BASE}/mcp/get_skill_detail"


# Grades
MCP_GRADES_BY_LEVEL = f"{BASE}/mcp/get_grades_by_level"
MCP_GRADES_BY_GROUP = f"{BASE}/mcp/get_grades_by_group"
MCP_GRADES_BY_STUDENT = f"{BASE}/mcp/get_grades_by_student"
MCP_GRADES_BY_MODULE = f"{BASE}/mcp/get_grades_by_module"
MCP_GRADES_BY_TOPIC = f"{BASE}/mcp/get_grades_by_topic"
MCP_GRADES_BY_ACTIVITY = f"{BASE}/mcp/get_grades_by_activity"

# Grades – summary & detail
MCP_GRADES_SUMMARY = f"{BASE}/mcp/get_grades_summary"
MCP_GRADE_DETAIL = f"{BASE}/mcp/get_grade_detail"


STATISTICS_MY_SCHOOLS = f"{BASE}/mcp/statistics/get_my_statistics_schools"
STATISTICS_MY_GROUPS_SUMMARY = f"{BASE}/mcp/statistics/get_my_groups_summary"
STATISTICS_MY_STUDENTS_SUMMARY = f"{BASE}/mcp/statistics/get_my_students_summary"
STATISTICS_MY_TOPICS_SUMMARY = f"{BASE}/mcp/statistics/get_my_topics_summary"
STATISTICS_LEVEL_STATS = f"{BASE}/mcp/statistics/get_level_stats"


MCP_HISTORICAL_BATCHES = f"{BASE}/mcp/get_historical_batches"
MCP_HISTORICAL_RECORDS = f"{BASE}/mcp/get_historical_records"
MCP_HISTORICAL_GRADES_SUMMARY = f"{BASE}/mcp/get_historical_grades_summary"


# Feedback
MCP_FEEDBACK_LIST = f"{BASE}/mcp/get_feedback_list"
MCP_FEEDBACK_DETAIL = f"{BASE}/mcp/get_feedback_detail"
MCP_FEEDBACK_V2_LIST = f"{BASE}/mcp/get_feedback_v2_list"
MCP_FEEDBACK_V2_DETAIL = f"{BASE}/mcp/get_feedback_v2_detail"


# Users
MCP_USERS_LIST = f"{BASE}/mcp/get_users_list"
MCP_USER_DETAIL = f"{BASE}/mcp/get_user_detail"


# Groups
MCP_GROUPS_LIST = f"{BASE}/mcp/get_groups_list"
MCP_GROUP_DETAIL = f"{BASE}/mcp/get_group_detail"


# Schools
MCP_SCHOOLS_LIST = f"{BASE}/mcp/get_schools_list"
MCP_SCHOOL_DETAIL = f"{BASE}/mcp/get_school_detail"

# Tags
MCP_TAGS_LIST = f"{BASE}/mcp/get_tags"

MCP_CATALOG_CHANGE_PREVIEW = f"{BASE}/mcp/catalog_change_preview"
MCP_CATALOG_CHANGE_APPLY = f"{BASE}/mcp/catalog_change_apply"
MCP_CATALOG_CHANGES_MINE = f"{BASE}/mcp/catalog_changes_mine"
MCP_CATALOG_CHANGE_ROLLBACK = f"{BASE}/mcp/catalog_change_rollback"

# Virtual Modules
MCP_CREATE_VIRTUAL_MODULE = f"{BASE}/mcp/create_virtual_module"
MCP_VIRTUAL_MODULES = f"{BASE}/mcp/get_virtual_modules_list"
MCP_VIRTUAL_MODULE_DETAIL = f"{BASE}/mcp/get_virtual_module_detail"
