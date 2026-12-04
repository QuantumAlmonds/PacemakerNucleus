# Running the Discovery cluster workflow

Run the step scripts from the `pacemakernucleus_3D_code` directory on the cluster. See the [local setup and batch-ID instructions](../README.md) for the current Python environment and checkpoint handling.

## User Requirements:
- An understanding of the NEURON simulation environment: https://neuron.yale.edu/neuron/
- Access to the Discovery Cluster: https://rc-docs.northeastern.edu/en/latest/get_started/get_access.html.
- Proficiency in Python.
- Proficiency with git and the command line.

Follow Discovery's Documentation for getting acquainted with the different types of hardware and software that are available for use. Additionally, read the section on how to use Slurm, which is software that allows you to monitor and schedule jobs to be run on the cluster.

## Note about the file structure
The data points for each step are generated and then split across multiple files before being simulated, then aggregated, and then shuttled to generate more points. This is to account for the increasinly growing number of points in each iteration step as not all of the points can be simulated in parallel on one node. The checkpoint files called Iteration files are saved in the Iteration_n folder where n is the iteration number. 

## Start to Finish Instructions
###### Clone this repository locally:
In a new shell,

`cd ~/Directory_where_you_want_to_store_the_code`
`git clone git@github.com:QuantumAlmonds/PacemakerNucleus.git`

Once the clone finishes, you will have a copy of the project saved locally to your directory. 

###### Setup a working directory on the cluster:
`ssh username@login.discovery.neu.edu`

enter password

`cd /scratch/cluster_username`

`mkdir N_Dimensional_Simulations`

`exit`

###### Transfer the project from the local directory to the remote directory:
`scp Directory_where_you_want_to_store_the_code/PacemakerNucleus cluster_username@login.discovery.neu.edu:/scratch/cluster_username/N_Dimensional_Simulations`

Once this file transfer is complete, we can begin modifying the code on the cluster to match our project specifications. 

###### Setting the parameter space variables:
In Initialize_grid.py, ensure the following:
`current_step = 0`

`sim_name = "name_of_simulations"`

Indices of sol_range correspond to indices of num_div.
`sol_range = [[0, 1], [0, 1], [0, 1], ...]` where the zeros and ones are replaces with the boundaries of the respective parameter ranges. 

`num_div = [X, Y, Z, ...]` where X, Y, Z, and successive values represent one fewer than the number of points along each respective range.

###### Modifying the modelled network:
In PN_Modeling.py, modify the PacemakerCell and RelayCell classes to match the geometry and biophysics of your cell types.
The shared `network_func` in `network.py` constructs the network for both simulation runners.

###### Modifying the behavior detection algorithm:
Edit `oscillation_frequency` in `oscillation.py` to change the detector used by both runners. The default measures the final somatic interspike interval of the fastest cell in each population, checks recent firing and compares the two rates. It returns the relay frequency on success and -1e-15 otherwise.

###### Checking status of jobs:
`squeue -u cluster_username`

will give you a list of all of your running jobs. Use this to determine when your jobs have completed. 
 
###### Running your first iteration:
Every part of the aglorithm is run via a step_* file. The file allocates the appropriate number of cpu cores, sets up the environment, loads the necessary modules, and runs a unique part of the algorithm.
Once you have completed your modifications, the first iteration can be started with the folowing command:
  
`sbatch step1.bash`

This will create the initial grid of points to be simulated. It will also create an initial Iteration file the saves the values of the frequencies of points in the N-dimensional parameter space. Find the last 6 digits of the time signature of the iteration file at the end of the previous step's slurm output file, which will be saved to your scratch directory after the previous job completes.

Depending on the number of points, you'll want to adjust the number of "splits" in the next step. 

`num splits = math.ceiling(num_total_points/((partition_allocation_length(hours)* num_cores_per_job) / worst_case_runtime_for_1_sim(hours)))`

is the equation I used to determine the number of splits for the next step

Once this job completes, call `vi step2.bash` and replace the first parameter of the python call with the time signature, replace the second parameter with 0(for the first iteration), and the third parameter with the number of splits you've previously calculated. Then save and exit the file with `(esc) + :wq`. 

`sbatch step2.bash`
  
Once the job completes:`vi step3.bash`

Substitute in the values in this call to mpirun in the bash file:
  
  `mpirun -n {#cores} python sim_network_split.py $SLURM_ARRAY_TASK_ID {iteration#} $SLURM_ARRAY_JOB_ID`
  
Save, exit and run with:

`(esc) + :wq`
  
`sbatch step3.bash`  

This will be the longest set of jobs you've run thus far. You will have to check 
  `squeue -u cluster_username`
until all jobs have completed.

Then retrieve the time signature saved from step_2.bash's output file.

replace variables:

`vi step4.bash`
 
`python aggregate_results.py {time_sig_step_2} {iteration} {num_splits}`

save and run

`sbatch step4.bash`

wait for the job to finish.

`vi step5.bash`
  
replace variables:

  `python generate_new_it.py {time_sig} {iteration}`

save and run

`sbatch step5.bash`

###### Running successive iterations:
Retrieve time signature and the number of new points generated from previous call to step5.bash.

`vi step2.bash`

re-calculate num_splits with new number of points.

replace variables:
`python Split_iteration.py {time_sig} {iteration} {num_splits}`

`sbatch step2.bash`

wait for the job to finish.

`sbatch step3.bash`

retrieve time signature from step2
wait for step3 to finish

`vi step4.bash`

replace variables:
`python aggregate_results.py {time_sig_step_2} {iteration} {num_splits}`
save

`sbatch step4.bash`

Wait for job to finish.
Retrieve time signature from previous job.

`vi step5.bash`

replace variables:
`python generate_new_it.py {time_sig} {iteration}`
save

`sbatch step5.bash`

Proceed back to step2 and repeat the step cycle until you have a final resolution of points fine enough. 

###### Running surface following:
Surface following follows the same step schema as the iteration steps; however, the sbatch calls to step1.bash and step5.bash are replaced with f_step1.bash and f_step5.bash respectively. 
Surface following will require many cycles through the steps; however, once the number of points being generated in each cycle is < 1000, you can rename the most recently saved iteration file to `next_step.pkl` and call `sbatch step_follow.bash`. This will automate the rest of the surface following so that the step files are not needed. This should only be done when it is more efficient to do so i.e. the number of new points is < 1000 as you can allocate a maximum of 1024 cores at once on the Discovery cluster. You'll want to allocate as many cores as you can without receiving the error that too many files are open. For me, this was ~350 cores.

###### Extracting the data from the cluster:
Once the surface following has completed, the file with all of the saved data will be labeled `finalized_surface.pkl`. This can be extracted from the cluster with the following schema:
`scp hartman.da@login.discovery.neu.edu:/scratch/hartman.da/network_simulations_3D/iterations/iteration_5/finalized_surface.pkl ~/Desktop`

Once this file is saved locally, you are ready to plot. 
###### Plotting the surface:
Analyses with 3 or fewer dimensions can be plotted with matplotlib in up to four dimensions where the fourth dimension can be represented by a color gradient along the frequency values that are saved. 
Plotting in greater than these dimensions will require the fitting of hyperplanes. Alternatively, you can plot cross-sections of the surface at different fixed coordinate values. 

## Example Surface
Vertical Crossection | Horizontal Crossection
:-------------------------:|:-------------------------:
![osc_points_gKp_3D](https://user-images.githubusercontent.com/24739064/95929434-fb272e00-0d91-11eb-8f8c-9cb0801ff5b8.png)| ![osc_points_gKr_3D](https://user-images.githubusercontent.com/24739064/95929435-fbbfc480-0d91-11eb-8f6a-45a66033edf5.png)
