<template>
	<div class="">
		<header
			class="sticky top-0 z-10 flex items-center justify-between border-b bg-surface-white px-3 py-2.5 sm:px-5"
		>
			<Breadcrumbs class="h-7" :items="breadcrumbs" />
		</header>

		<div v-if="dashboardData.loading" class="flex items-center justify-center p-20">
			<LoadingIndicator class="w-8 h-8 text-ink-gray-5" />
		</div>

		<div v-else-if="dashboardData.error" class="p-5">
			<div class="bg-red-50 border border-red-200 rounded-md p-4">
				<p class="text-red-700">{{ __('Error loading dashboard data') }}: {{ dashboardData.error }}</p>
			</div>
		</div>

		<div v-else-if="dashboardData.data" class="p-5 space-y-6">
			<!-- Overall Statistics -->
			<div>
				<h2 class="text-2xl font-semibold mb-4">{{ __('Learning Overview') }}</h2>
				<div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6 gap-4">
					<Tooltip :text="__('Total courses you are enrolled in')">
						<NumberChart
							class="border rounded-md"
							:config="{
								title: 'Enrolled Courses',
								value: dashboardData.data.overall_stats.total_courses_enrolled,
							}"
						/>
					</Tooltip>
					<Tooltip :text="__('Courses you have completed')">
						<NumberChart
							class="border rounded-md"
							:config="{
								title: 'Completed',
								value: dashboardData.data.overall_stats.completed_courses,
							}"
						/>
					</Tooltip>
					<Tooltip :text="__('Courses currently in progress')">
						<NumberChart
							class="border rounded-md"
							:config="{
								title: 'In Progress',
								value: dashboardData.data.overall_stats.in_progress_courses,
							}"
						/>
					</Tooltip>
					<Tooltip :text="__('Certificates earned')">
						<NumberChart
							class="border rounded-md"
							:config="{
								title: 'Certificates',
								value: dashboardData.data.overall_stats.certificates_earned,
							}"
						/>
					</Tooltip>
					<Tooltip :text="__('Total quizzes taken')">
						<NumberChart
							class="border rounded-md"
							:config="{
								title: 'Quizzes Taken',
								value: dashboardData.data.overall_stats.total_quizzes_taken,
							}"
						/>
					</Tooltip>
					<Tooltip :text="__('Total assignments submitted')">
						<NumberChart
							class="border rounded-md"
							:config="{
								title: 'Assignments',
								value: dashboardData.data.overall_stats.total_assignments_submitted,
							}"
						/>
					</Tooltip>
				</div>
			</div>

			<!-- Knowledge State Section -->
			<div v-if="dashboardData.data.knowledge_state.has_knowledge_data">
				<h2 class="text-2xl font-semibold mb-4">{{ __('Knowledge Assessment') }}</h2>
				<div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4 mb-4">
					<div class="border rounded-md p-4 bg-surface-gray-1">
						<div class="text-sm text-ink-gray-7">{{ __('Chapters Assessed') }}</div>
						<div class="text-3xl font-bold mt-1">
							{{ dashboardData.data.knowledge_state.total_chapters }}
						</div>
					</div>
					<div class="border rounded-md p-4 bg-green-50">
						<div class="text-sm text-green-700">{{ __('Proficient') }}</div>
						<div class="text-3xl font-bold mt-1 text-green-700">
							{{ dashboardData.data.knowledge_state.proficient }}
						</div>
					</div>
					<div class="border rounded-md p-4 bg-red-50">
						<div class="text-sm text-red-700">{{ __('Needs Attention') }}</div>
						<div class="text-3xl font-bold mt-1 text-red-700">
							{{ dashboardData.data.knowledge_state.needs_intervention }}
						</div>
					</div>
					<div class="border rounded-md p-4 bg-blue-50">
						<div class="text-sm text-blue-700">{{ __('Avg. Confidence') }}</div>
						<div class="text-3xl font-bold mt-1 text-blue-700">
							{{ dashboardData.data.knowledge_state.average_confidence }}%
						</div>
					</div>
				</div>

				<!-- Knowledge State Table -->
				<div v-if="dashboardData.data.knowledge_state.states.length > 0" class="border rounded-md overflow-hidden">
					<div class="bg-surface-gray-1 px-4 py-3 font-semibold border-b">
						{{ __('Chapter-by-Chapter Understanding') }}
					</div>
					<div class="overflow-x-auto">
						<table class="w-full">
							<thead class="bg-surface-gray-1 border-b">
								<tr>
									<th class="px-4 py-3 text-left text-sm font-semibold">{{ __('Chapter') }}</th>
									<th class="px-4 py-3 text-left text-sm font-semibold">{{ __('Understanding') }}</th>
									<th class="px-4 py-3 text-left text-sm font-semibold">{{ __('Confidence') }}</th>
									<th class="px-4 py-3 text-left text-sm font-semibold">{{ __('Trend') }}</th>
									<th class="px-4 py-3 text-left text-sm font-semibold">{{ __('Assessments') }}</th>
									<th class="px-4 py-3 text-left text-sm font-semibold">{{ __('Last Assessed') }}</th>
								</tr>
							</thead>
							<tbody>
								<tr
									v-for="state in dashboardData.data.knowledge_state.states"
									:key="state.name"
									class="border-b hover:bg-surface-gray-1"
								>
									<td class="px-4 py-3 text-sm">{{ state.chapter_title }}</td>
									<td class="px-4 py-3">
										<span
											:class="getUnderstandingBadgeClass(state.understanding_level)"
											class="px-2 py-1 rounded text-xs font-medium"
										>
											{{ state.understanding_level }}
										</span>
									</td>
									<td class="px-4 py-3 text-sm">{{ state.confidence_score }}%</td>
									<td class="px-4 py-3">
										<span
											:class="getTrendBadgeClass(state.improvement_trend)"
											class="px-2 py-1 rounded text-xs font-medium"
										>
											{{ state.improvement_trend }}
										</span>
									</td>
									<td class="px-4 py-3 text-sm">{{ state.assessment_count }}</td>
									<td class="px-4 py-3 text-sm text-ink-gray-7">
										{{ formatDate(state.last_assessed) }}
									</td>
								</tr>
							</tbody>
						</table>
					</div>
				</div>
			</div>

			<!-- Course Progress Section -->
			<div v-if="dashboardData.data.course_progress.length > 0">
				<h2 class="text-2xl font-semibold mb-4">{{ __('Course Progress') }}</h2>
				<div class="grid grid-cols-1 md:grid-cols-2 gap-4">
					<div
						v-for="course in dashboardData.data.course_progress"
						:key="course.course_name"
						class="border rounded-md p-4 hover:shadow-md transition-shadow"
					>
						<div class="flex justify-between items-start mb-2">
							<h3 class="font-semibold text-lg">{{ course.course_title }}</h3>
							<span class="text-sm font-medium text-ink-gray-7">{{ course.progress }}%</span>
						</div>
						<div class="w-full bg-surface-gray-2 rounded-full h-2 mb-3">
							<div
								class="bg-blue-500 h-2 rounded-full"
								:style="{ width: `${course.progress}%` }"
							></div>
						</div>
						<div class="text-sm text-ink-gray-7">
							<div v-if="course.current_lesson_title">
								{{ __('Current lesson') }}: {{ course.current_lesson_title }}
							</div>
							<div>{{ __('Total lessons') }}: {{ course.total_lessons }}</div>
						</div>
					</div>
				</div>
			</div>

			<!-- Quiz and Assignment Performance -->
			<div class="grid grid-cols-1 lg:grid-cols-2 gap-6">
				<!-- Quiz Performance -->
				<div v-if="dashboardData.data.quiz_performance.total_quizzes > 0">
					<h2 class="text-2xl font-semibold mb-4">{{ __('Quiz Performance') }}</h2>
					<div class="border rounded-md p-4 mb-4">
						<div class="grid grid-cols-3 gap-4 text-center">
							<div>
								<div class="text-sm text-ink-gray-7">{{ __('Total Quizzes') }}</div>
								<div class="text-2xl font-bold mt-1">
									{{ dashboardData.data.quiz_performance.total_quizzes }}
								</div>
							</div>
							<div>
								<div class="text-sm text-ink-gray-7">{{ __('Average Score') }}</div>
								<div class="text-2xl font-bold mt-1 text-blue-600">
									{{ dashboardData.data.quiz_performance.average_score }}%
								</div>
							</div>
							<div>
								<div class="text-sm text-ink-gray-7">{{ __('Passed') }}</div>
								<div class="text-2xl font-bold mt-1 text-green-600">
									{{ dashboardData.data.quiz_performance.passed_count }}
								</div>
							</div>
						</div>
					</div>
					<div v-if="dashboardData.data.quiz_performance.recent_submissions.length > 0" class="border rounded-md">
						<div class="bg-surface-gray-1 px-4 py-3 font-semibold border-b">
							{{ __('Recent Quiz Submissions') }}
						</div>
						<div class="divide-y">
							<div
								v-for="quiz in dashboardData.data.quiz_performance.recent_submissions"
								:key="quiz.quiz_name"
								class="px-4 py-3 flex justify-between items-center hover:bg-surface-gray-1"
							>
								<div>
									<div class="font-medium">{{ quiz.quiz_title }}</div>
									<div class="text-sm text-ink-gray-7">{{ formatDate(quiz.date) }}</div>
								</div>
								<div class="text-right">
									<div
										:class="{
											'text-green-600': quiz.score >= 75,
											'text-blue-600': quiz.score >= 50 && quiz.score < 75,
											'text-red-600': quiz.score < 50,
										}"
										class="font-bold"
									>
										{{ quiz.score }}%
									</div>
								</div>
							</div>
						</div>
					</div>
				</div>

				<!-- Assignment Performance -->
				<div v-if="dashboardData.data.assignment_performance.total_assignments > 0">
					<h2 class="text-2xl font-semibold mb-4">{{ __('Assignment Performance') }}</h2>
					<div class="border rounded-md p-4 mb-4">
						<div class="grid grid-cols-3 gap-4 text-center">
							<div>
								<div class="text-sm text-ink-gray-7">{{ __('Total') }}</div>
								<div class="text-2xl font-bold mt-1">
									{{ dashboardData.data.assignment_performance.total_assignments }}
								</div>
							</div>
							<div>
								<div class="text-sm text-ink-gray-7">{{ __('Graded') }}</div>
								<div class="text-2xl font-bold mt-1 text-green-600">
									{{ dashboardData.data.assignment_performance.graded_count }}
								</div>
							</div>
							<div>
								<div class="text-sm text-ink-gray-7">{{ __('Pending') }}</div>
								<div class="text-2xl font-bold mt-1 text-yellow-600">
									{{ dashboardData.data.assignment_performance.pending_count }}
								</div>
							</div>
						</div>
					</div>
					<div v-if="dashboardData.data.assignment_performance.recent_submissions.length > 0" class="border rounded-md">
						<div class="bg-surface-gray-1 px-4 py-3 font-semibold border-b">
							{{ __('Recent Assignment Submissions') }}
						</div>
						<div class="divide-y">
							<div
								v-for="assignment in dashboardData.data.assignment_performance.recent_submissions"
								:key="assignment.assignment_name"
								class="px-4 py-3 flex justify-between items-center hover:bg-surface-gray-1"
							>
								<div>
									<div class="font-medium">{{ assignment.assignment_title }}</div>
									<div class="text-sm text-ink-gray-7">{{ formatDate(assignment.date) }}</div>
								</div>
								<div class="text-right">
									<span
										:class="{
											'bg-green-100 text-green-700': assignment.status === 'Graded',
											'bg-yellow-100 text-yellow-700': assignment.status === 'Submitted',
											'bg-blue-100 text-blue-700': assignment.status === 'Not Graded',
										}"
										class="px-2 py-1 rounded text-xs font-medium"
									>
										{{ assignment.status }}
									</span>
									<div v-if="assignment.grade" class="text-sm font-medium mt-1">
										{{ assignment.grade }}
									</div>
								</div>
							</div>
						</div>
					</div>
				</div>
			</div>

			<!-- Certificates -->
			<div v-if="dashboardData.data.certificates.length > 0">
				<h2 class="text-2xl font-semibold mb-4">{{ __('Certificates Earned') }}</h2>
				<div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
					<div
						v-for="cert in dashboardData.data.certificates"
						:key="cert.name"
						class="border rounded-md p-4 bg-gradient-to-br from-yellow-50 to-orange-50"
					>
						<div class="flex items-start">
							<div class="flex-shrink-0 text-3xl mr-3">🏆</div>
							<div>
								<h3 class="font-semibold">{{ cert.certificate_name || cert.course }}</h3>
								<p class="text-sm text-ink-gray-7 mt-1">
									{{ __('Issued on') }}: {{ formatDate(cert.issue_date) }}
								</p>
							</div>
						</div>
					</div>
				</div>
			</div>

			<!-- Empty State -->
			<div
				v-if="!hasAnyData"
				class="text-center py-20"
			>
				<div class="text-6xl mb-4">📊</div>
				<h3 class="text-xl font-semibold mb-2">{{ __('No Data Yet') }}</h3>
				<p class="text-ink-gray-7">
					{{ __('Start taking courses, quizzes, and assignments to see your progress here.') }}
				</p>
			</div>
		</div>
	</div>
</template>

<script setup>
import {
	Breadcrumbs,
	createResource,
	NumberChart,
	Tooltip,
	LoadingIndicator,
	usePageMeta,
} from 'frappe-ui'
import { computed } from 'vue'
import { sessionStore } from '../stores/session'

const { brand } = sessionStore()

const breadcrumbs = computed(() => {
	return [
		{
			label: 'Student Dashboard',
			route: {
				name: 'StudentDashboard',
			},
		},
	]
})

const dashboardData = createResource({
	url: 'lms.lms.api.get_student_dashboard_data',
	auto: true,
})

const hasAnyData = computed(() => {
	if (!dashboardData.data) return false

	const stats = dashboardData.data.overall_stats
	return (
		stats.total_courses_enrolled > 0 ||
		stats.total_quizzes_taken > 0 ||
		stats.total_assignments_submitted > 0 ||
		stats.certificates_earned > 0
	)
})

const formatDate = (dateString) => {
	if (!dateString) return 'N/A'
	const date = new Date(dateString)
	return date.toLocaleDateString('en-US', {
		year: 'numeric',
		month: 'short',
		day: 'numeric',
	})
}

const getUnderstandingBadgeClass = (level) => {
	const classes = {
		'Mastery': 'bg-purple-100 text-purple-700',
		'Proficient': 'bg-green-100 text-green-700',
		'Developing': 'bg-blue-100 text-blue-700',
		'Struggling': 'bg-yellow-100 text-yellow-700',
		'Needs Intervention': 'bg-red-100 text-red-700',
		'Not Measured': 'bg-gray-100 text-gray-700',
	}
	return classes[level] || 'bg-gray-100 text-gray-700'
}

const getTrendBadgeClass = (trend) => {
	const classes = {
		'Improving': 'bg-green-100 text-green-700',
		'Stable': 'bg-blue-100 text-blue-700',
		'Declining': 'bg-red-100 text-red-700',
		'Insufficient Data': 'bg-gray-100 text-gray-700',
	}
	return classes[trend] || 'bg-gray-100 text-gray-700'
}

usePageMeta(() => {
	return {
		title: __('Student Dashboard'),
		icon: brand.favicon,
	}
})
</script>
